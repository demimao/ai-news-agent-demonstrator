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
from fastapi import APIRouter, Response, HTTPException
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

    # Run independent operations in parallel: LDA, TF-IDF, topic label
    # Category label depends on LDA keywords, so we wait for LDA first
    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        # Submit independent tasks (LDA, TF-IDF, topic label)
        print(f"[CLUSTER_{cluster_id}] Preparing LDA input: {len(articles_as_dicts)} articles")
        print(f"[CLUSTER_{cluster_id}] Sample article: {articles_as_dicts[0] if articles_as_dicts else 'None'}")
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
        
        # Wait for LDA keywords first (needed for category labeling)
        try:
            lda_result = lda_future.result(timeout=60)  # 60s timeout for LDA
            if lda_result:
                lda_keywords = lda_result.get("lda_labels", [])
                print(f"[CLUSTER_{cluster_id}] LDA result keys: {list(lda_result.keys())}")
                print(f"[CLUSTER_{cluster_id}] LDA keywords ({len(lda_keywords)}): {lda_keywords}")
                if not lda_keywords:
                    print(f"[CLUSTER_{cluster_id}] ⚠️  WARNING: LDA returned empty labels!")
                    print(f"[CLUSTER_{cluster_id}] Full LDA result: {lda_result}")
            else:
                print(f"[CLUSTER_{cluster_id}] ⚠️  WARNING: LDA returned None!")
                lda_keywords = []
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] ❌ LDA generation failed: {e}")
            import traceback
            traceback.print_exc()
            lda_keywords = []
        
        # Now submit category labeling with LDA keywords
        category_future = executor.submit(
            lambda: generate_cluster_label_with_llama(
                cluster_summary=cluster_summary,
                article_count=len(articles_in_cluster),
                lda_keywords=lda_keywords,  # Pass LDA keywords here
                use_lda=True, 
                is_noise_cluster=cluster_id == -1,
            )
        )
        
        # Wait for remaining tasks
        try:
            tfidf_keywords = tfidf_future.result()
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] TF-IDF extraction failed: {e}")
            tfidf_keywords = []
        
        try:
            subcategory = topic_future.result()
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] Topic labeling failed: {e}")
            subcategory = ""
        
        try:
            category = category_future.result()
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] Category labeling failed: {e}")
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
async def cluster_summary_endpoint(payload: ClusterSummaryRequest, response: Response):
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
    
    # Validate input
    if not payload.articles:
        raise HTTPException(
            status_code=400,
            detail="No articles provided in request"
        )
    
    if len(payload.articles) > 100:
        raise HTTPException(
            status_code=400,
            detail=f"Too many articles ({len(payload.articles)}). Maximum is 100."
        )

    # ---- Prepare articles for clustering ----
    article_map = {}
    article_list_for_clustering = []

    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        if not text:
            continue  # Skip empty articles
        article_map[art.url] = art
        article_list_for_clustering.append({
            "url": art.url,
            "text": text,
        })
    
    if not article_list_for_clustering:
        raise HTTPException(
            status_code=400,
            detail="No valid articles found after processing (all articles are empty)"
        )

    # ---- Cluster articles ----
    try:
        print(f"[CLUSTER_SUMMARY] Clustering {len(article_list_for_clustering)} articles...")
        logger.info(f"Clustering {len(article_list_for_clustering)} articles...")
        clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
        print(f"[CLUSTER_SUMMARY] Found {len(clusters)} clusters")
        logger.info(f"Found {len(clusters)} clusters")
    except Exception as e:
        logger.error(f"Clustering failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Clustering failed: {str(e)}"
        )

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
        try:
            cluster_results = await asyncio.gather(*tasks, return_exceptions=True)
        except Exception as e:
            logger.error(f"Cluster processing failed: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Cluster processing failed: {str(e)}"
            )
        
        # Filter out exceptions and None results
        valid_results = []
        for i, result in enumerate(cluster_results):
            if isinstance(result, Exception):
                logger.error(f"Cluster {i} processing failed: {result}", exc_info=True)
                continue
            if result is not None:
                valid_results.append(result)
        
        print(f"[CLUSTER_SUMMARY] All clusters processed. Returning {len(valid_results)} results")
        logger.info(f"All clusters processed. {len(valid_results)}/{len(cluster_results)} succeeded")
    
    # Use valid results (already filtered above)
    results = valid_results
    
    # Add keep-alive headers for long-running requests
    response.headers["Connection"] = "keep-alive"
    response.headers["Keep-Alive"] = "timeout=1800, max=1000"

    return ClusterSummaryResponse(
        request_id=payload.request_id,
        summary_type="cluster_summary",
        cluster_count=len(results),
        clusters=results,
        processed_at=datetime.utcnow().isoformat(),
    )
