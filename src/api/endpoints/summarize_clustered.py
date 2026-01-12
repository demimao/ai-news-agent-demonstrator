"""
summarize_clustered.py
=====================

Cluster-based summarization endpoint (cluster summaries only).

Purpose
-------
This endpoint runs an end-to-end pipeline that:
- Clusters articles by semantic similarity
- Generates one LLaMA summary per cluster
- Assigns each cluster to a fixed news category

This endpoint generates:
- Per-cluster summaries (one summary per topic cluster)
- A global mega summary (combining all cluster summaries)

It is primarily intended for:
- Topic grouping views with global overview
- Debugging clustering + summarization quality
- Frontend layouts that display both topic sections and a global digest
"""

from datetime import datetime
from typing import List
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama, summarize_mega_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from topic_labeling.llama_topic_labeler import generate_cluster_topic_label

logger = logging.getLogger(__name__)

# Maximum articles per request to prevent timeouts
MAX_ARTICLES_PER_REQUEST = 100


class SummarizeClusteredRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]


class SummarizeClusteredResponse(BaseModel):
    request_id: str
    summary_type: str = "clustered_summary"
    cluster_count: int
    clusters: List[dict]
    mega_summary: str = ""  # Global summary combining all cluster summaries
    processed_at: str


router = APIRouter(tags=["summarization", "clustering"])


def _process_single_cluster(
    cluster: dict,
    article_list_for_clustering: List[dict],
    article_by_url: dict,
) -> dict:
    """Process a single cluster synchronously (for use in thread pool)."""
    cluster_id = cluster["cluster_id"]
    article_urls = cluster["article_urls"]
    
    print(f"[CLUSTER_{cluster_id}] Starting processing with {len(article_urls)} articles")

    # Combine article texts for this cluster
    cluster_texts = [
        a["text"]
        for a in article_list_for_clustering
        if a["url"] in article_urls
    ]
    combined_text = " ".join(cluster_texts)
    print(f"[CLUSTER_{cluster_id}] Combined text length: {len(combined_text)} characters")

    # Generate cluster summary (must complete first)
    print(f"[CLUSTER_{cluster_id}] Calling summarize_cluster_with_llama...")
    try:
        cluster_summary = summarize_cluster_with_llama(
            text=str(combined_text),
            language="en",
        )
        print(f"[CLUSTER_{cluster_id}] Summary generated ({len(cluster_summary)} chars)")
    except Exception as e:
        print(f"[CLUSTER_{cluster_id}] ERROR in summarize_cluster_with_llama: {e}")
        raise

    # Run topic label and category label in parallel (both depend on summary)
    print(f"[CLUSTER_{cluster_id}] Generating topic and category labels in parallel...")
    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        topic_future = executor.submit(
            lambda: generate_cluster_topic_label(cluster_summary=cluster_summary)
        )
        category_future = executor.submit(
            lambda: generate_cluster_label_with_llama(
                cluster_summary=cluster_summary,
                article_count=len(article_list_for_clustering),
                use_lda=True,
                is_noise_cluster=(cluster_id == -1),
            )
        )
        
        try:
            topic_label = topic_future.result()
            print(f"[CLUSTER_{cluster_id}] Topic label: {topic_label}")
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] ERROR in generate_cluster_topic_label: {e}")
            topic_label = ""
        
        try:
            category_label = category_future.result()
            print(f"[CLUSTER_{cluster_id}] Category label: {category_label}")
        except Exception as e:
            print(f"[CLUSTER_{cluster_id}] ERROR in generate_cluster_label_with_llama: {e}")
            category_label = "General News"
    
    print(f"[CLUSTER_{cluster_id}] Completed processing")

    return {
        "cluster_id": cluster_id,
        "topic_label": topic_label,
        "category": category_label,
        "topic_summary": cluster_summary,
        "articles": [
            {
                "url": article_by_url[url].url,
                "title": article_by_url[url].title,
            }
            for url in article_urls
            if url in article_by_url
        ],
    }


@router.post("/summarize_clustered", response_model=SummarizeClusteredResponse)
async def summarize_clustered_endpoint(payload: SummarizeClusteredRequest, response: Response):
    """
    Cluster articles and generate one summary per cluster, plus a global mega summary.

    Processing Steps
    ----------------
    1. Convert articles into text payloads for embedding
    2. Cluster articles using SBERT embeddings + HDBSCAN
    3. For each cluster (processed in parallel):
        - Concatenate article texts
        - Generate a cluster-level summary using LLaMA
        - Assign the cluster to one of five fixed news categories
    4. Generate a global mega summary from all cluster summaries
    5. Return per-cluster summaries, mega summary, and metadata

    Constraints
    -----------
    - No category-level summarization
    - No tone, style, or format rewriting
    - Input articles must already be filtered upstream
    - Maximum 100 articles per request (to prevent timeouts)

    Intended Usage
    --------------
    - Topic-based article groupings
    - Frontend sectioned views
    - Internal inspection of clustering behavior
    - Intermediate pipeline step for higher-level summaries

    Parameters
    ----------
    payload : SummarizeClusteredRequest
        Request containing article list and metadata.

    Returns
    -------
    SummarizeClusteredResponse
        Cluster summaries with category labels and article references.
    """
    
    # Validate request size immediately
    if len(payload.articles) > MAX_ARTICLES_PER_REQUEST:
        raise HTTPException(
            status_code=400,
            detail=f"Too many articles. Maximum {MAX_ARTICLES_PER_REQUEST} articles per request. "
                   f"Received {len(payload.articles)} articles. "
                   f"Please split into smaller batches."
        )
    
    # Send immediate acknowledgment headers to keep connection alive
    response.headers["X-Request-Id"] = payload.request_id
    response.headers["X-Status"] = "processing"
    response.headers["Connection"] = "keep-alive"
    
    logger.info(f"Processing {len(payload.articles)} articles for request {payload.request_id}")

    # ---- Prepare articles for clustering ----
    article_by_url = {}
    article_list_for_clustering = []

    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_by_url[art.url] = art
        article_list_for_clustering.append(
            {
                "url": art.url,
                "text": text,
            }
        )

    # ---- Cluster articles ----
    logger.info(f"Clustering {len(article_list_for_clustering)} articles...")
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    logger.info(f"Found {len(clusters)} clusters")

    # ---- Process clusters in parallel for better performance ----
    loop = asyncio.get_event_loop()
    
    # Use ThreadPoolExecutor to run blocking LLaMA calls in parallel
    with ThreadPoolExecutor(max_workers=min(5, len(clusters))) as executor:
        tasks = [
            loop.run_in_executor(
                executor,
                _process_single_cluster,
                cluster,
                article_list_for_clustering,
                article_by_url,
            )
            for cluster in clusters
        ]
        
        # Wait for all clusters to be processed
        logger.info(f"Processing {len(tasks)} clusters in parallel...")
        cluster_payloads = await asyncio.gather(*tasks)
        logger.info("All clusters processed")

    # ---- Generate global mega summary from all cluster summaries ----
    mega_summary = ""
    if cluster_payloads:
        logger.info("Generating mega summary...")
        # Combine all cluster summaries into one text
        all_cluster_summaries = "\n\n".join([
            cluster["topic_summary"]
            for cluster in cluster_payloads
        ])
        
        # Generate mega summary from all cluster summaries (run in thread pool)
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            mega_summary = await loop.run_in_executor(
                executor,
                summarize_mega_with_llama,
                all_cluster_summaries,
                int(len(cluster_payloads)),
                "en",
            )
        logger.info("Mega summary generated")

    return SummarizeClusteredResponse(
        request_id=payload.request_id,
        summary_type="clustered_summary",
        cluster_count=int(len(cluster_payloads)),
        clusters=cluster_payloads,
        mega_summary=mega_summary,
        processed_at=datetime.utcnow().isoformat(),
    )
