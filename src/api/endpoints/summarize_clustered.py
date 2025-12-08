from datetime import datetime
from typing import List, Literal
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.summarizer_llama import mega_summary_from_article_summaries, summarize_cluster_with_llama
from llm_engine.tone_rewriter_llama import rewrite_tone
from clustering.cluster_pipeline import cluster_articles
from clustering.topic_labeler import generate_cluster_label

SummaryLength = Literal["short", "medium", "long"]
Tone = Literal["neutral", "liberal", "conservative"]

class SummarizeClusteredRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    summary_length: SummaryLength = "medium"
    tone: Tone = "neutral"
    articles: List[Article]

class SummarizeClusteredResponse(BaseModel):
    request_id: str
    summary_type: str = "clustered_mega_summary"
    cluster_count: int
    clusters: List[dict]
    mega_summary: str
    processed_at: str

router = APIRouter(tags=["summarization", "clustering"])

@router.post("/summarize_clustered", response_model=SummarizeClusteredResponse)
def summarize_clustered_endpoint(payload: SummarizeClusteredRequest):
    """
    End-to-end: Cluster → Per-cluster summaries (cluster-aware length) → Mega-summary.
    Summary length adapts based on the number of clusters detected.
    """
    # Build article map
    article_map = {}
    article_list_for_clustering = []
    
    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_map[art.id] = art
        article_list_for_clustering.append({
            "id": art.id,
            "text": text
        })
    
    # Cluster articles
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    total_clusters = len(clusters)
    
    backend = get_summarizer_backend()
    cluster_summaries: List[str] = []
    cluster_payloads: List[dict] = []
    
    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]
        label = cluster.get("label")
        
        # Combine articles in cluster
        cluster_texts = [a["text"] for a in article_list_for_clustering 
                        if a["id"] in article_ids]
        combined_text = " ".join(cluster_texts)
        
        # Summarize with cluster-aware length (adapts to total_clusters)
        cluster_summary = summarize_cluster_with_llama(
            text=combined_text,
            num_clusters=total_clusters,  # Pass total cluster count
            language="en",
        )
        
        # Apply tone if needed
        if payload.tone != "neutral":
            cluster_summary = rewrite_tone(cluster_summary, payload.tone)
        
        # Generate label if not present
        if not label:
            label = generate_cluster_label(cluster_summary)
        
        cluster_summaries.append(cluster_summary)
        cluster_payloads.append({
            "cluster_id": cluster_id,
            "label": label,
            "topic_summary": cluster_summary,
            "articles": [{"id": a.id, "title": a.title} 
                        for a in payload.articles if a.id in article_ids],
        })
    
    # Generate mega-summary from cluster summaries
    mega_summary = ""
    if cluster_summaries:
        # Use the mega-summary function that combines cluster summaries
        mega_summary = mega_summary_from_article_summaries(
            article_summaries=cluster_summaries,
            summary_length=payload.summary_length,
            language="en",
        )
        
        if payload.tone != "neutral":
            mega_summary = rewrite_tone(mega_summary, payload.tone)
    
    return SummarizeClusteredResponse(
        request_id=payload.request_id,
        cluster_count=len(cluster_payloads),
        clusters=cluster_payloads,
        mega_summary=mega_summary,
        processed_at=datetime.utcnow().isoformat(),
    )