"""
cluster_pipeline.py
===================
End-to-end clustering pipeline that groups articles by topic similarity.
Clusters that take the value -1 (noise) are put into a misc folder so that they are used in mega summaries
KMeans is mostly redundant here. HDBSCAN fits our use case better because it auto-detects topic count 
and handles noise. We can keep KMeans as an optional fallback, but HDBSCAN is the default.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import KMeans
from hdbscan import HDBSCAN

from src.clustering.embeddings import encode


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
        if article.get("id") is None:
            continue
        texts.append(
            (article.get("title", "") + ". ") * 2 +
            article.get("body", "")
        )
        article_ids.append(str(article["id"]))

    # Get embeddings
    embeddings = encode(texts)
    
    # Perform clustering
    if method == "kmeans":
        # Auto-determine n_clusters if not provided
        if n_clusters is None:
            # Heuristic: sqrt of article count, but at least 2 and at most 10
            n_clusters = max(2, min(10, int(np.sqrt(len(texts)))))

        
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
    for cluster_id, article_ids in clusters_dict.items():
        result.append({"cluster_id": cluster_id, 
                       "article_ids": article_ids,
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
    article_by_id = {
        str(a["id"]): {
            "id": str(a["id"]),
            "title": a.get("title", ""),
            "body": a.get("body", ""),
        }
        for a in articles
        if a.get("id") is not None
    }

    clusters_for_summarization = []

    for cluster in clusters:
        clusters_for_summarization.append({
            "cluster_id": cluster["cluster_id"],
            "articles": [
                article_by_id[aid]
                for aid in cluster["article_ids"]
                if aid in article_by_id
            ],
        })

    return clusters_for_summarization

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