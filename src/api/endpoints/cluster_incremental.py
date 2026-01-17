"""
cluster_incremental.py
======================

Incremental clustering endpoint that matches new articles to existing clusters.

Purpose
-------
This endpoint uses incremental clustering to match new articles to existing clusters
instead of re-clustering from scratch. This is more efficient for live data streams.

Design Notes
------------
- Summarizes articles first (prevents truncation)
- Matches article summaries to existing cluster centroids
- Creates new clusters for unmatched articles
- Updates existing clusters with new articles
- Compatible with PostgreSQL (can migrate storage layer later)
"""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_articles_batch
from clustering.cluster_pipeline import cluster_articles_incremental
from clustering.cluster_storage import load_clusters, update_index

logger = logging.getLogger(__name__)


class IncrementalClusterRequest(BaseModel):
    """Request model for incremental clustering."""
    request_id: str
    articles: List[Article]
    similarity_threshold: float = 0.7  # Minimum similarity to match to existing cluster
    use_existing_clusters: bool = True  # Whether to use incremental mode
    min_cluster_size: int = 2  # Minimum cluster size for new clusters


class ClusterMatchInfo(BaseModel):
    """Information about cluster matching."""
    cluster_id: str
    article_ids: List[str]
    is_new: bool  # Whether this is a newly created cluster
    matched_from: Optional[str] = None  # Existing cluster_id if matched
    article_count: int


class IncrementalClusterResponse(BaseModel):
    """Response model for incremental clustering."""
    request_id: str
    total_articles: int
    matched_articles: int  # Articles matched to existing clusters
    new_articles: int  # Articles in newly created clusters
    clusters: List[ClusterMatchInfo]
    total_existing_clusters: int  # Total active clusters before processing
    processed_at: str


router = APIRouter(tags=["clustering", "incremental"])


@router.post("/cluster_incremental", response_model=IncrementalClusterResponse)
async def cluster_incremental_endpoint(payload: IncrementalClusterRequest, response: Response):
    """
    Cluster articles incrementally, matching to existing clusters when possible.

    Processing Steps
    ----------------
    1. Summarize articles individually (prevents truncation)
    2. Generate embeddings for article summaries
    3. Match each article to existing clusters (cosine similarity)
    4. Add matched articles to existing clusters (updates centroids)
    5. Cluster unmatched articles together
    6. Create new clusters for unmatched articles
    7. Return cluster assignments

    Benefits
    --------
    - Efficient: Reuses existing clusters instead of re-clustering
    - Fast: Only processes new articles
    - Persistent: Clusters are stored and updated over time
    - Scalable: Works well with live data streams

    Constraints
    -----------
    - Articles must not be empty
    - Similarity threshold between 0.0 and 1.0
    - Minimum cluster size at least 1

    Parameters
    ----------
    payload : IncrementalClusterRequest
        Request containing articles and clustering parameters.

    Returns
    -------
    IncrementalClusterResponse
        Cluster assignments with matching information.
    """
    
    # Validate input
    if not payload.articles:
        raise HTTPException(
            status_code=400,
            detail="Articles list cannot be empty"
        )
    
    if not 0.0 <= payload.similarity_threshold <= 1.0:
        raise HTTPException(
            status_code=400,
            detail="similarity_threshold must be between 0.0 and 1.0"
        )
    
    if payload.min_cluster_size < 1:
        raise HTTPException(
            status_code=400,
            detail="min_cluster_size must be at least 1"
        )
    
    # Get count of existing clusters
    existing_clusters = load_clusters()
    total_existing_clusters = len([c for c in existing_clusters.values() if c.get("status") == "active"])
    
    # Send acknowledgment headers
    response.headers["X-Request-Id"] = payload.request_id
    response.headers["X-Status"] = "processing"
    response.headers["Connection"] = "keep-alive"
    
    logger.info(f"Processing {len(payload.articles)} articles incrementally for request {payload.request_id}")
    
    # ---- Step 1: Summarize articles individually first (prevents truncation) ----
    logger.info(f"Step 1: Summarizing {len(payload.articles)} articles individually...")
    
    articles_for_summarization = []
    article_by_id = {}
    
    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        if not text:
            continue
        article_by_id[art.id] = art
        articles_for_summarization.append({
            "id": art.id,
            "text": text,
            "title": art.title,
            "body": art.body,
        })
    
    if not articles_for_summarization:
        raise HTTPException(
            status_code=400,
            detail="No valid articles found after processing (all articles are empty)"
        )
    
    # Summarize articles in parallel
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=5) as executor:
        summarized_articles = await loop.run_in_executor(
            executor,
            summarize_articles_batch,
            articles_for_summarization,
            100,  # target_words_per_article
            "en",  # language
            5,     # max_workers
        )
    
    logger.info(f"Summarized {len(summarized_articles)} articles")
    
    # Create mapping from article ID to summary
    article_id_to_summary = {}
    for art_summary in summarized_articles:
        article_id = art_summary.get("id")
        summary = art_summary.get("summary", "")
        if not summary:
            # Fallback to original text if summary failed
            for orig in articles_for_summarization:
                if orig.get("id") == article_id:
                    summary = orig.get("text", "")
                    break
        article_id_to_summary[article_id] = summary
    
    # ---- Step 2: Prepare summarized articles for clustering ----
    article_list_for_clustering = []
    for art_summary in summarized_articles:
        article_id = art_summary.get("id")
        summary = article_id_to_summary.get(article_id, "")
        if summary:  # Only include articles with valid summaries
            article_list_for_clustering.append({
                "id": article_id,
                "text": summary,  # Use summary instead of full text
            })
    
    # ---- Step 3: Cluster incrementally ----
    logger.info(f"Step 2: Clustering {len(article_list_for_clustering)} article summaries incrementally...")
    
    try:
        clusters = cluster_articles_incremental(
            articles=article_list_for_clustering,
            similarity_threshold=payload.similarity_threshold,
            min_cluster_size=payload.min_cluster_size,
            method="hdbscan",
            use_existing_clusters=payload.use_existing_clusters,
        )
        logger.info(f"Found {len(clusters)} clusters (some matched, some new)")
    except Exception as e:
        logger.error(f"Incremental clustering failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Incremental clustering failed: {str(e)}"
        )
    
    # Update cluster index
    try:
        update_index(load_clusters())
    except Exception as e:
        logger.warning(f"Failed to update cluster index: {e}")
    
    # Calculate statistics
    matched_articles = sum(
        len(c.get("article_ids", []))
        for c in clusters
        if not c.get("is_new", True)
    )
    new_articles = sum(
        len(c.get("article_ids", []))
        for c in clusters
        if c.get("is_new", False)
    )
    
    # Format response
    cluster_info_list = [
        ClusterMatchInfo(
            cluster_id=str(c.get("cluster_id", "")),
            article_ids=c.get("article_ids", []),
            is_new=c.get("is_new", False),
            matched_from=c.get("matched_from"),
            article_count=len(c.get("article_ids", [])),
        )
        for c in clusters
    ]
    
    return IncrementalClusterResponse(
        request_id=payload.request_id,
        total_articles=len(payload.articles),
        matched_articles=matched_articles,
        new_articles=new_articles,
        clusters=cluster_info_list,
        total_existing_clusters=total_existing_clusters,
        processed_at=datetime.utcnow().isoformat(),
    )
