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
from typing import List
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama


class ClusterSummaryRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]


class ClusterInfo(BaseModel):
    cluster_id: int
    label: str
    topic_summary: str
    articles: List[Article]


class ClusterSummaryResponse(BaseModel):
    request_id: str
    summary_type: str = "cluster_summary"
    cluster_count: int
    clusters: List[ClusterInfo]
    processed_at: str


router = APIRouter(tags=["clustering"])


@router.post("/cluster_summary", response_model=ClusterSummaryResponse)
def cluster_summary_endpoint(payload: ClusterSummaryRequest):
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
        article_map[art.id] = art
        article_list_for_clustering.append({
            "id": art.id,
            "text": text,
        })

    # ---- Cluster articles ----
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    total_clusters = len(clusters)

    results: List[ClusterInfo] = []

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]

        # ---- Combine article texts for this cluster ----
        cluster_texts = [
            a["text"]
            for a in article_list_for_clustering
            if a["id"] in article_ids
        ]
        combined_text = " ".join(cluster_texts)

        # ---- Generate cluster summary ----
        cluster_summary = summarize_cluster_with_llama(
            text=combined_text,
            language="en",
        )

        # ---- Assign fixed category label using LLaMA ----
        label = generate_cluster_label_with_llama(
            cluster_summary=cluster_summary,
            article_count=len(article_list_for_clustering),
            use_lda=True, 
            is_noise_cluster=cluster_id == -1, # noise clusters are always assigned to General News
        )

        results.append(
            ClusterInfo(
                cluster_id=cluster_id,
                label=label,
                topic_summary=cluster_summary,
                articles=[article_map[aid] for aid in article_ids if aid in article_map],
            )
        )

    return ClusterSummaryResponse(
        request_id=payload.request_id,
        cluster_count=len(results),
        clusters=results,
        processed_at=datetime.utcnow().isoformat(),
    )
