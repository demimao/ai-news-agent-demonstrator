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

from clustering.embeddings import encode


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
        List of article dicts with at least 'url' and 'text' keys.
        Expected format: [{"url": "art1", "text": "..."}, ...]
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
            "article_urls": List[str],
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
    article_urls = []

    for article in filtered_articles:
        if article.get("url") is None:
            continue
        # Support both "body" and "text" keys for article content
        article_body = article.get("body") or article.get("text", "")
        article_title = article.get("title", "")
        texts.append(
            (article_title + ". ") * 2 + article_body if article_title else article_body
        )
        article_urls.append(str(article["url"]))

    # Get embeddings
    embeddings = encode(texts)
    
    # Handle edge case: not enough articles to cluster
    if len(embeddings) < 2:
        if len(embeddings) == 1:
            return [{"cluster_id": 0, "article_urls": article_urls, "label": None}]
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
    noise_article_urls: List[str] = []

    for idx, cluster_id in enumerate(cluster_labels):
        article_url = article_urls[idx]

        if article_url is None:
            continue

        # Noise handling
        if cluster_id == -1:
            noise_article_urls.append(article_url)
            continue

        cluster_id_int = int(cluster_id)
        clusters_dict.setdefault(cluster_id_int, []).append(article_url)
    
    # Create output structure
    result = []
    for cluster_id, article_urls_list in clusters_dict.items():
        result.append({"cluster_id": cluster_id, 
                       "article_urls": article_urls_list,
                       "label": None})
    
    # Handle noise articles (HDBSCAN returns -1 for noise)
    if noise_article_urls:
        misc_cluster_id = max(clusters_dict.keys(), default=-1) + 1
        result.append({
            "cluster_id": misc_cluster_id,
            "article_urls": noise_article_urls,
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
    Attach full article objects (url, title, body) to each cluster.
    """
    article_by_url = {
        str(a["url"]): {
            "url": str(a["url"]),
            "title": a.get("title", ""),
            "body": a.get("body", ""),
        }
        for a in articles
        if a.get("url") is not None
    }

    clusters_for_summarization = []

    for cluster in clusters:
        clusters_for_summarization.append({
            "cluster_id": cluster["cluster_id"],
            "articles": [
                article_by_url[url]
                for url in cluster["article_urls"]
                if url in article_by_url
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