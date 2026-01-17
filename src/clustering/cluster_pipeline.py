"""
cluster_pipeline.py
===================
End-to-end clustering pipeline that groups articles by topic similarity.
Clusters that take the value -1 (noise) are put into a misc folder so that they are used in mega summaries
KMeans is mostly redundant here. HDBSCAN fits our use case better because it auto-detects topic count 
and handles noise. We can keep KMeans as an optional fallback, but HDBSCAN is the default.

Incremental Clustering Support
-------------------------------
This module now supports incremental clustering mode, where new articles can be matched to existing
clusters instead of re-clustering from scratch. Use cluster_articles_incremental() for this mode.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import KMeans
from hdbscan import HDBSCAN

from clustering.embeddings import encode
from clustering.incremental_clustering import (
    match_to_existing_clusters,
    add_article_to_cluster,
    create_new_cluster_from_articles,
)
from clustering.incremental_clustering import (
    match_to_existing_clusters,
    add_article_to_cluster,
    create_new_cluster_from_articles,
)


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
    filtered_articles = [
        a for a in articles
        if a.get("language", "en") == "en"  # default to English if not specified
    ]

    texts = []
    article_ids = []

    for article in filtered_articles:
        # Support both 'id' and 'url' for backward compatibility during migration
        article_id = article.get("id") or article.get("url")
        if article_id is None:
            continue
        # Support both "body" and "text" keys for article content
        article_body = article.get("body") or article.get("text", "")
        article_title = article.get("title", "")
        texts.append(
            (article_title + ". ") * 2 + article_body if article_title else article_body
        )
        article_ids.append(str(article_id))

    # Get embeddings
    embeddings = encode(texts)
    
    # Handle edge case: not enough articles to cluster
    if len(embeddings) < 2:
        if len(embeddings) == 1:
            return [{"cluster_id": 0, "article_ids": article_ids, "label": None}]
        else:
            return []
    
    # Perform clustering
    if method == "kmeans":
        # Auto-determine n_clusters if not provided
        if n_clusters is None:
            # Heuristic: sqrt of article count, but at least 2 and at most 10
            n_clusters = max(2, min(10, int(np.sqrt(len(texts)))))

        
        clusterer = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)  # type: ignore[arg-type]
        cluster_labels = clusterer.fit_predict(embeddings)
    
    elif method == "hdbscan":
        # Adjust min_samples based on number of articles
        # HDBSCAN requires min_samples < number of points for k-nearest neighbors
        num_points = len(embeddings)
        
        # Use more reasonable min_samples for better clustering granularity
        # For larger datasets, use a higher min_samples to encourage more clusters
        if num_points > 100:
            adjusted_min_samples = min(5, num_points - 1)
        elif num_points > 50:
            adjusted_min_samples = min(3, num_points - 1)
        else:
            adjusted_min_samples = min(1, num_points - 1) if num_points > 1 else 1
        
        # min_cluster_size can be at most num_points, but we want at least 2 when possible
        adjusted_min_cluster_size = min(min_cluster_size, num_points)
        
        clusterer = HDBSCAN(
            min_cluster_size=adjusted_min_cluster_size,
            min_samples=adjusted_min_samples,
            metric="euclidean",
            cluster_selection_method="eom",  # "eom" (Excess of Mass) tends to produce more clusters than "leaf"
        )
        cluster_labels = clusterer.fit_predict(embeddings)
    
    else:
        raise ValueError(f"Unknown clustering method: {method}")
    
    # Group articles by cluster
    clusters_dict: Dict[int, List[str]] = {}
    noise_article_ids: List[str] = []

    for idx, cluster_id in enumerate(cluster_labels):
        article_id = article_ids[idx]

        if article_id is None:
            continue

        # Noise handling
        if cluster_id == -1:
            noise_article_ids.append(article_id)
            continue

        cluster_id_int = int(cluster_id)
        clusters_dict.setdefault(cluster_id_int, []).append(article_id)
    
    # Create output structure
    result = []
    for cluster_id, article_ids_list in clusters_dict.items():
        result.append({"cluster_id": cluster_id, 
                       "article_ids": article_ids_list,
                       "label": None})
    
    # Handle noise articles (HDBSCAN returns -1 for noise)
    if noise_article_ids:
        misc_cluster_id = max(clusters_dict.keys(), default=-1) + 1
        result.append({
            "cluster_id": misc_cluster_id,
            "article_ids": noise_article_ids,
            "label": None,  # Will be labeled later (e.g. "Other topics")
        })
    
    return result

"""
- Clustering outputs structure only (cluster_id, article_ids)
- Summarization consumes clusters with full article text
- No labels or categories exist at this stage
"""

def attach_articles_to_clusters(
    clusters: List[Dict[str, Any]],
    articles: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Attach full article objects (id, title, body) to each cluster.
    """
    article_by_id = {}
    for a in articles:
        # Support both 'id' and 'url' for backward compatibility
        article_id = a.get("id") or a.get("url")
        if article_id is not None:
            article_by_id[str(article_id)] = {
                "id": str(article_id),
                "title": a.get("title", ""),
                "body": a.get("body", ""),
            }

    clusters_for_summarization = []

    for cluster in clusters:
        # Support both 'article_ids' and 'article_urls' for backward compatibility
        article_ids = cluster.get("article_ids") or cluster.get("article_urls", [])
        clusters_for_summarization.append({
            "cluster_id": cluster["cluster_id"],
            "articles": [
                article_by_id[aid]
                for aid in article_ids
                if aid in article_by_id
            ],
        })

    return clusters_for_summarization


def cluster_articles_incremental(
    articles: List[Dict[str, Any]],
    similarity_threshold: float = 0.7,
    min_cluster_size: int = 2,
    method: str = "hdbscan",
    use_existing_clusters: bool = True,
) -> List[Dict[str, Any]]:
    """
    Cluster articles incrementally, matching to existing clusters when possible.
    
    This function:
    1. Tries to match each article to existing clusters
    2. Creates new clusters for unmatched articles
    3. Falls back to full clustering if no existing clusters or too many unmatched
    
    Parameters
    ----------
    articles : List[Dict[str, Any]]
        List of article dicts with at least 'id' and 'text' keys.
        Expected format: [{"id": "art1", "text": "..."}, ...]
    similarity_threshold : float, default 0.7
        Minimum similarity score to match article to existing cluster.
    min_cluster_size : int, default 2
        Minimum cluster size for new clusters.
    method : str, default "hdbscan"
        Clustering method for unmatched articles: "hdbscan" or "kmeans".
    use_existing_clusters : bool, default True
        Whether to use existing clusters (False = full clustering).
    
    Returns
    -------
    List[Dict[str, Any]]
        List of cluster dicts with:
        {
            "cluster_id": str,  # UUID for new clusters, existing ID for matched
            "article_ids": List[str],
            "label": Optional[str],
            "is_new": bool,  # Whether this is a newly created cluster
            "matched_from": Optional[str],  # Existing cluster_id if matched
        }
    """
    if not articles:
        return []
    
    # Extract texts and IDs
    filtered_articles = [
        a for a in articles
        if a.get("language", "en") == "en"
    ]
    
    texts = []
    article_ids = []
    
    for article in filtered_articles:
        article_id = article.get("id") or article.get("url")
        if article_id is None:
            continue
        article_body = article.get("body") or article.get("text", "")
        article_title = article.get("title", "")
        texts.append(
            (article_title + ". ") * 2 + article_body if article_title else article_body
        )
        article_ids.append(str(article_id))
    
    if not texts:
        return []
    
    # Generate embeddings
    embeddings = encode(texts)
    
    if len(embeddings) == 0:
        return []
    
    # If not using existing clusters, fall back to full clustering
    if not use_existing_clusters:
        return cluster_articles(articles, method=method, min_cluster_size=min_cluster_size)
    
    # Match articles to existing clusters
    matched_articles: Dict[str, str] = {}  # article_id -> cluster_id
    unmatched_indices: List[int] = []
    unmatched_articles: List[Dict[str, Any]] = []
    unmatched_embeddings: List[np.ndarray] = []
    
    for idx, (article_id, embedding) in enumerate(zip(article_ids, embeddings)):
        best_match_id, candidates = match_to_existing_clusters(
            article_embedding=embedding,
            similarity_threshold=similarity_threshold,
            top_k=3,
        )
        
        if best_match_id:
            matched_articles[article_id] = best_match_id
            # Add article to cluster (updates centroid)
            try:
                add_article_to_cluster(
                    cluster_id=best_match_id,
                    article_id=article_id,
                    article_embedding=embedding,
                )
            except Exception as e:
                print(f"[INCREMENTAL_CLUSTERING] Error adding article {article_id} to cluster {best_match_id}: {e}")
                # Fall back to unmatched
                unmatched_indices.append(idx)
                unmatched_articles.append({
                    "id": article_id,
                    "text": texts[idx],
                })
                unmatched_embeddings.append(embedding)
        else:
            unmatched_indices.append(idx)
            unmatched_articles.append({
                "id": article_id,
                "text": texts[idx],
            })
            unmatched_embeddings.append(embedding)
    
    # Group matched articles by cluster
    matched_clusters: Dict[str, List[str]] = {}
    for article_id, cluster_id in matched_articles.items():
        matched_clusters.setdefault(cluster_id, []).append(article_id)
    
    result = []
    
    # Add matched clusters
    for cluster_id, matched_article_ids in matched_clusters.items():
        result.append({
            "cluster_id": cluster_id,
            "article_ids": matched_article_ids,
            "label": None,
            "is_new": False,
            "matched_from": cluster_id,
        })
    
    # Cluster unmatched articles
    if unmatched_articles:
        print(f"[INCREMENTAL_CLUSTERING] {len(unmatched_articles)} articles unmatched, clustering them...")
        
        # Use full clustering for unmatched articles
        unmatched_clusters = cluster_articles(
            unmatched_articles,
            method=method,
            min_cluster_size=min_cluster_size,
        )
        
        # Create new clusters from unmatched articles
        for cluster in unmatched_clusters:
            cluster_article_ids = cluster.get("article_ids", [])
            if not cluster_article_ids:
                continue
            
            # Get embeddings for this cluster
            cluster_embeddings = {}
            for i, aid in enumerate(article_ids):
                if aid in cluster_article_ids and i in unmatched_indices:
                    idx_in_unmatched = unmatched_indices.index(i)
                    cluster_embeddings[aid] = unmatched_embeddings[idx_in_unmatched]
            
            # Create new cluster
            try:
                new_cluster = create_new_cluster_from_articles(
                    article_ids=cluster_article_ids,
                    article_embeddings=cluster_embeddings,
                    embedding_model="sentence-transformers/all-MiniLM-L6-v2",
                )
                
                result.append({
                    "cluster_id": new_cluster["cluster_id"],
                    "article_ids": cluster_article_ids,
                    "label": None,
                    "is_new": True,
                    "matched_from": None,
                })
            except Exception as e:
                print(f"[INCREMENTAL_CLUSTERING] Error creating new cluster: {e}")
                # Fall back to simple cluster structure
                result.append({
                    "cluster_id": f"temp_{len(result)}",
                    "article_ids": cluster_article_ids,
                    "label": None,
                    "is_new": True,
                    "matched_from": None,
                })
    
    return result


"""
# Local test only:
# In production, the article list will be passed from the frontend via the API,
# not loaded from a local JSON file.

from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parents[2]
input_path = BASE_DIR / "data" / "input" / "m2_articles_1_test.json"

with input_path.open("r", encoding="utf-8") as f:
    articles = json.load(f)
"""