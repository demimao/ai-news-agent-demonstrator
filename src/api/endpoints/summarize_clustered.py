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

Unlike higher-level endpoints, this endpoint:
- Does NOT generate category-level summaries
- Does NOT generate a global / mega summary

It is primarily intended for:
- Topic grouping views
- Debugging clustering + summarization quality
- Frontend layouts that display topic sections without a global digest
"""

from datetime import datetime
from typing import List
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama


class SummarizeClusteredRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]


class SummarizeClusteredResponse(BaseModel):
    request_id: str
    summary_type: str = "clustered_summary"
    cluster_count: int
    clusters: List[dict]
    processed_at: str


router = APIRouter(tags=["summarization", "clustering"])


@router.post("/summarize_clustered", response_model=SummarizeClusteredResponse)
def summarize_clustered_endpoint(payload: SummarizeClusteredRequest):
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
    4. Return per-cluster summaries and metadata

    Constraints
    -----------
    - No category-level summarization
    - No global / mega summary
    - No tone, style, or format rewriting
    - Input articles must already be filtered upstream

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

    # ---- Prepare articles for clustering ----
    article_by_id = {}
    article_list_for_clustering = []

    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_by_id[art.id] = art
        article_list_for_clustering.append(
            {
                "id": art.id,
                "text": text,
            }
        )

    # ---- Cluster articles ----
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")

    cluster_payloads: List[dict] = []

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

        # ---- Assign fixed category label ----
        label = generate_cluster_label_with_llama(
            cluster_summary=cluster_summary,
            article_count=len(article_list_for_clustering),
            use_lda=True,  # LDA can be enabled later if needed
            is_noise_cluster=cluster_id == -1,
        )

        cluster_payloads.append(
            {
                "cluster_id": cluster_id,
                "label": label,
                "topic_summary": cluster_summary,
                "articles": [
                    {
                        "id": article_by_id[a_id].id,
                        "title": article_by_id[a_id].title,
                    }
                    for a_id in article_ids
                    if a_id in article_by_id
                ],
            }
        )

    return SummarizeClusteredResponse(
        request_id=payload.request_id,
        cluster_count=len(cluster_payloads),
        clusters=cluster_payloads,
        processed_at=datetime.utcnow().isoformat(),
    )
