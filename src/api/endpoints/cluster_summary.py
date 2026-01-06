"""
cluster_summary.py
==================

Cluster-based article summarization endpoint.

Purpose
-------
This endpoint groups a batch of articles into topical clusters using
embedding-based clustering, generates one summary per cluster using LLaMA,
and assigns each cluster to a fixed news category using LLaMA-based
classification.

This endpoint operates at the **article → cluster → summary** level and
does NOT generate a global or category-level mega summary.

Design Notes
------------
- Articles are assumed to be pre-filtered upstream (frontend / n8n)
- Clustering is performed using SBERT embeddings + HDBSCAN
- Each cluster is summarized independently
- Cluster summaries are used to assign one of five fixed categories:
    * Global Politics
    * Economics
    * Sports
    * Events
    * General News
- No tone, style, or format rewriting is applied
- Output language is always English

This endpoint is primarily used for:
- Topic grouping views
- Category pages that need per-topic sections
- Inspection and debugging of clustering quality
"""

from datetime import datetime
from typing import List, Optional, Dict
from fastapi import APIRouter
from pydantic import BaseModel
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging
import sys

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from topic_labeling.llama_topic_labeler import generate_cluster_topic_label
from topic_labeling.lda_pipeline import generate_lda_labels_for_cluster
from topic_labeling.tfidf_pipeline import extract_tfidf_keywords

# Configure logging to output to console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class ClusterSummaryRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]

class ClusterInfo(BaseModel):
    cluster_id: int
    category: str
    subcategory: str
    topic_summary: str
    articles: List[Article]
    article_count: int
    keywords: Optional[Dict[str, List[str]]] = None


class ClusterSummaryResponse(BaseModel):
    request_id: str
    summary_type: str = "cluster_summary"
    cluster_count: int
    clusters: List[ClusterInfo]
    processed_at: str


router = APIRouter(tags=["clustering"])


def _process_single_cluster_with_keywords(
    cluster: dict,
    article_list_for_clustering: List[dict],
    article_map: dict,
) -> Optional[ClusterInfo]:
    """Process a single cluster synchronously (for use in thread pool)."""
    cluster_id = cluster["cluster_id"]
    article_urls = cluster.get("article_urls", [])
    print(f"[CLUSTER_{cluster_id}] Starting processing with {len(article_urls)} articles")

    if not article_urls:
        return None

    # Combine article texts for this cluster
    cluster_texts = [
        a["text"]
        for a in article_list_for_clustering
        if a["url"] in article_urls
    ]
    combined_text = " ".join(cluster_texts).strip()

    if not combined_text:
        return None

    # Get articles for this cluster
    articles_in_cluster = [
        article_map[url]
        for url in article_urls 
        if url in article_map
    ]

    if not articles_in_cluster:
        return None

    # Prepare data for parallel keyword extraction (independent of LLaMA calls)
    articles_as_dicts = [
        {
            "id": art.url,
            "title": art.title,
            "body": art.body,
        }
        for art in articles_in_cluster
    ]
    article_texts = [f"{a.title}. {a.body}" for a in articles_in_cluster]
    
    # Generate cluster summary (blocking - needed for subsequent steps)
    cluster_summary = summarize_cluster_with_llama(
        text=str(combined_text),
        language="en",
    )

    # Run independent operations in parallel: LDA, TF-IDF, topic label, category label
    # Topic and category labels depend on summary, but can run in parallel with each other
    # LDA and TF-IDF are completely independent
    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        # Submit all independent tasks
        lda_future = executor.submit(
            lambda: generate_lda_labels_for_cluster(
                cluster={
                    "cluster_id": cluster_id,
                    "articles": articles_as_dicts,
                },
                num_topics=3,
            )
        )
        tfidf_future = executor.submit(
            lambda: extract_tfidf_keywords(
                texts=article_texts,
                top_k=5,
            )
        )
        topic_future = executor.submit(
            lambda: generate_cluster_topic_label(
                cluster_summary=cluster_summary,
                max_words=4,
            )
        )
        category_future = executor.submit(
            lambda: generate_cluster_label_with_llama(
                cluster_summary=cluster_summary,
                article_count=len(articles_in_cluster),
                use_lda=True, 
                is_noise_cluster=cluster_id == -1,
            )
        )
        
        # Wait for all to complete
        try:
            lda_result = lda_future.result()
            lda_keywords = lda_result.get("lda_labels", []) if lda_result else []
        except Exception:
            lda_keywords = []
        
        try:
            tfidf_keywords = tfidf_future.result()
        except Exception:
            tfidf_keywords = []
        
        try:
            subcategory = topic_future.result()
        except Exception:
            subcategory = ""
        
        try:
            category = category_future.result()
        except Exception:
            category = "General News"
    
    print(f"[CLUSTER_{cluster_id}] Completed: category={category}, subcategory={subcategory}, lda_keywords={len(lda_keywords)}, tfidf_keywords={len(tfidf_keywords)}")

    return ClusterInfo(
        cluster_id=cluster_id,
        category=category,
        subcategory=subcategory,
        topic_summary=cluster_summary,
        articles=articles_in_cluster,
        article_count=len(articles_in_cluster),
        keywords={
            "lda": lda_keywords,
            "tfidf": tfidf_keywords,
        },
    )


@router.post("/cluster_summary", response_model=ClusterSummaryResponse)
async def cluster_summary_endpoint(payload: ClusterSummaryRequest):
    """
    Cluster articles and generate one summary per cluster.

    Processing Steps
    ----------------
    1. Convert articles into text payloads for embedding
    2. Cluster articles using SBERT embeddings + HDBSCAN
    3. For each cluster:
        - Concatenate article texts
        - Generate a cluster-level summary using LLaMA
        - Assign the cluster to one of five fixed news categories
    4. Return structured cluster summaries and metadata

    Constraints
    -----------
    - No category-level or global mega summary
    - No tone or style rewriting
    - No hierarchical summarization unless required internally by LLaMA
    - Input articles must already be filtered upstream

    Intended Usage
    --------------
    - Topic-oriented article grouping
    - Category landing pages
    - Frontend section headers
    - Clustering quality evaluation

    Parameters
    ----------
    payload : ClusterSummaryRequest
        Request containing articles and metadata.

    Returns
    -------
    ClusterSummaryResponse
        Cluster summaries with category labels and associated articles.
    """

    # ---- Prepare articles for clustering ----
    article_map = {}
    article_list_for_clustering = []

    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_map[art.url] = art
        article_list_for_clustering.append({
            "url": art.url,
            "text": text,
        })

    # ---- Cluster articles ----
    print(f"[CLUSTER_SUMMARY] Clustering {len(article_list_for_clustering)} articles...")
    logger.info(f"Clustering {len(article_list_for_clustering)} articles...")
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    print(f"[CLUSTER_SUMMARY] Found {len(clusters)} clusters")
    logger.info(f"Found {len(clusters)} clusters")

    # Handle empty clusters
    if not clusters:
        return ClusterSummaryResponse(
            request_id=payload.request_id,
            summary_type="cluster_summary",
            cluster_count=0,
            clusters=[],
            processed_at=datetime.utcnow().isoformat(),
        )

    # ---- Process clusters in parallel for better performance ----
    loop = asyncio.get_event_loop()
    
    # Use ThreadPoolExecutor to run blocking LLaMA calls in parallel
    with ThreadPoolExecutor(max_workers=min(5, len(clusters))) as executor:
        tasks = [
            loop.run_in_executor(
                executor,
                _process_single_cluster_with_keywords,
                cluster,
                article_list_for_clustering,
                article_map,
            )
            for cluster in clusters
        ]
        
        # Wait for all clusters to be processed
        print(f"[CLUSTER_SUMMARY] Processing {len(tasks)} clusters in parallel...")
        logger.info(f"Processing {len(tasks)} clusters in parallel...")
        cluster_results = await asyncio.gather(*tasks)
        print(f"[CLUSTER_SUMMARY] All clusters processed. Returning {len([r for r in cluster_results if r is not None])} results")
        logger.info("All clusters processed")
    
    # Filter out None results (skipped clusters)
    results = [r for r in cluster_results if r is not None]

    return ClusterSummaryResponse(
        request_id=payload.request_id,
        summary_type="cluster_summary",
        cluster_count=len(results),
        clusters=results,
        processed_at=datetime.utcnow().isoformat(),
    )
