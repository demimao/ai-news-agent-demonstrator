"""
cluster_pipeline.py
===================
End-to-end clustering pipeline that groups articles by topic similarity.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import KMeans
from sklearn.cluster import HDBSCAN

from clustering.embedder import get_embeddings


def cluster_articles(
    articles: List[Dict[str, Any]],
    method: str = "hdbscan",
    n_clusters: Optional[int] = None,
    min_cluster_size: int = 2,
) -> List[Dict[str, Any]]:
    """
    Cluster articles by topic similarity using embeddings.
    
    Parameters
    ----------
    articles : List[Dict[str, Any]]
        List of article dicts with at least 'id' and 'text' keys.
        Expected format: [{"id": "art1", "text": "..."}, ...]
    method : str, default "kmeans"
        Clustering method: "kmeans" or "hdbscan"
    n_clusters : Optional[int], default None
        For KMeans: number of clusters. If None, auto-determines based on article count.
    min_cluster_size : int, default 2
        For HDBSCAN: minimum cluster size.
    
    Returns
    -------
    List[Dict[str, Any]]
        List of cluster dicts with:
        {
            "cluster_id": int,
            "article_ids": List[str],
            "label": Optional[str]  # Generated later if needed
        }
    """
    if not articles:
        return []
    
    # Extract texts and IDs (preserve index alignment with embeddings)
    texts = [a.get("text", "") for a in articles]
    article_ids: List[Optional[str]] = [str(a.get("id")) if a.get("id") is not None else None for a in articles]
    
    # Get embeddings
    embeddings = get_embeddings(texts)
    
    # Perform clustering
    if method == "kmeans":
        # Auto-determine n_clusters if not provided
        if n_clusters is None:
            # Heuristic: sqrt of article count, but at least 2 and at most 10
            n_clusters = max(2, min(10, int(np.sqrt(len(articles)))))
        
        clusterer = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)  # type: ignore[arg-type]
        cluster_labels = clusterer.fit_predict(embeddings)
    
    elif method == "hdbscan":
        clusterer = HDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=1,
            metric="euclidean",
        )
        cluster_labels = clusterer.fit_predict(embeddings)
    
    else:
        raise ValueError(f"Unknown clustering method: {method}")
    
    # Group articles by cluster
    clusters_dict: Dict[int, List[str]] = {}
    for idx, cluster_id in enumerate(cluster_labels):
        # Skip noise points (HDBSCAN returns -1 for noise)
        if cluster_id == -1:
            continue
        # Convert numpy integer to Python int for type safety
        cluster_id_int = int(cluster_id)
        if cluster_id_int not in clusters_dict:
            clusters_dict[cluster_id_int] = []
        # Ensure article_id is not None before appending
        article_id = article_ids[idx]
        if article_id is not None:
            clusters_dict[cluster_id_int].append(article_id)
    
    # Convert to list format
    result = []
    for cluster_id, aids in clusters_dict.items():
        result.append({
            "cluster_id": int(cluster_id),
            "article_ids": aids,
            "label": None,  # Will be generated later if needed
        })
    
    # Fallback: If HDBSCAN returns no clusters (all articles are noise),
    # treat all articles as a single cluster to ensure summarization still happens
    if method == "hdbscan" and len(result) == 0:
        # Collect all article IDs (including those marked as noise)
        all_article_ids = [
            str(a.get("id")) for a in articles 
            if a.get("id") is not None
        ]
        if all_article_ids:
            result.append({
                "cluster_id": 0,
                "article_ids": all_article_ids,
                "label": None,
            })
    
    return result