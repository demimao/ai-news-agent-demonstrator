from datetime import datetime
from typing import List, Literal
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from clustering.topic_labeler import generate_cluster_label

SummaryLength = Literal["short", "medium", "long"]

class ClusterSummaryRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    summary_length: SummaryLength = "medium"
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
    Cluster articles and generate summaries for each cluster.
    Summary length adapts based on the total number of clusters.
    """
    # Build article map (no preprocessing - crawler provides clean data)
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
    results: List[ClusterInfo] = []
    
    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]
        
        # Combine articles in this cluster
        cluster_texts = [article_list_for_clustering[i]["text"] 
                        for i, a in enumerate(article_list_for_clustering) 
                        if a["id"] in article_ids]
        combined_text = " ".join(cluster_texts)
        
        # Summarize with cluster-aware length (adapts to total_clusters)
        cluster_summary = summarize_cluster_with_llama(
            text=combined_text,
            num_clusters=total_clusters,  # Pass total cluster count
            language="en",
        )
        
        # Generate label
        label = cluster.get("label") or generate_cluster_label(cluster_summary)
        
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