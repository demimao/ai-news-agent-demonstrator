from datetime import datetime
from typing import List
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from clustering.topic_labeler_llama_ import generate_cluster_label


class SummarizeClusteredRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]


class SummarizeClusteredResponse(BaseModel):
    request_id: str
    summary_type: str = "cluster_summary"
    cluster_count: int
    clusters: List[dict]
    processed_at: str


router = APIRouter(tags=["summarization", "clustering"])


@router.post("/summarize_clustered", response_model=SummarizeClusteredResponse)
def summarize_clustered_endpoint(payload: SummarizeClusteredRequest):
    """
    End-to-end:
    - Cluster articles
    - For each cluster: summarize all its articles into one topic summary
    - Return only per-cluster summaries (no category / mega summaries)
    """

    # Build list for clustering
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

    # Cluster articles
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")

    cluster_payloads: List[dict] = []

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]
        label = cluster.get("label")

        # Combine all article texts in this cluster
        cluster_texts = [
            a["text"]
            for a in article_list_for_clustering
            if a["id"] in article_ids
        ]
        combined_text = " ".join(cluster_texts)

        # Per-cluster summary (LLaMA)
        cluster_summary = summarize_cluster_with_llama(
            text=combined_text,
            language="en",
        )

        # Generate a topic label if missing
        if not label:
            label = generate_cluster_label(cluster_summary)

        cluster_payloads.append(
            {
                "cluster_id": cluster_id,
                "label": label,
                "topic_summary": cluster_summary,
                "articles": [
                    {"id": article_by_id[a_id].id, "title": article_by_id[a_id].title}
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
