from typing import List
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from clustering.cluster_pipeline import cluster_articles
from src.clustering.topic_labeler_llama_ import generate_cluster_label


class ClusterArticlesRequest(BaseModel):
    """Request model for clustering articles."""
    articles: List[Article]


class ClusterInfo(BaseModel):
    """Information about a single cluster."""
    cluster_id: int
    label: str
    articles: List[str]  # List of article IDs


class ClusterArticlesResponse(BaseModel):
    """Response model for clustered articles."""
    clusters: List[ClusterInfo]


router = APIRouter(tags=["clustering"])


@router.post("/cluster_articles", response_model=ClusterArticlesResponse)
def cluster_articles_endpoint(payload: ClusterArticlesRequest):
    """
    Cluster articles by topic similarity.
    Returns clusters with labels and article IDs.
    """
    # Build article list for clustering (no preprocessing - crawler provides clean data)
    article_list_for_clustering = []
    article_map = {}
    
    for art in payload.articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_map[art.id] = art
        article_list_for_clustering.append({
            "id": art.id,
            "text": text
        })
    
    # Cluster articles using HDBSCAN
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    
    # Generate labels for each cluster
    results: List[ClusterInfo] = []
    
    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]
        
        # Combine articles in this cluster for label generation
        cluster_texts = [
            article_list_for_clustering[i]["text"] 
            for i, a in enumerate(article_list_for_clustering) 
            if a["id"] in article_ids
        ]
        combined_text = " ".join(cluster_texts)
        
        # Generate label from combined text
        # If cluster already has a label, use it; otherwise generate one
        if cluster.get("label"):
            label = cluster["label"]
        else:
            # Use combined text (truncated to reasonable length) for label generation
            # The label generator works best with meaningful context
            context = combined_text[:500] if len(combined_text) > 500 else combined_text
            label = generate_cluster_label(context)
        
        results.append(
            ClusterInfo(
                cluster_id=cluster_id,
                label=label,
                articles=article_ids,
            )
        )
    
    return ClusterArticlesResponse(clusters=results)
