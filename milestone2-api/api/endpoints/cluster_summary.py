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
from typing import List, Optional, Dict
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from topic_labeling.llama_topic_labeler import generate_cluster_topic_label
from topic_labeling.lda_pipeline import generate_lda_labels_for_cluster
from topic_labeling.tfidf_pipeline import extract_tfidf_keywords

class ClusterSummaryRequest(BaseModel):
    request_id: str
    filters_used: dict = {}
    articles: List[Article]

class ClusterInfo(BaseModel):
    cluster_id: int
    category: str # one of the 5
    subcategory: str # LLaMA-generated cluster topic
    topic_summary: str
    articles: List[Article]
    article_count: int
    keywords: Optional[Dict[str, List[str]]] = None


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
        article_map[art.url] = art
        article_list_for_clustering.append({
            "url": art.url,
            "text": text,
        })

    # ---- Cluster articles ----
    clusters = cluster_articles(article_list_for_clustering, method="hdbscan")
    #total_clusters = len(clusters)

    # Handle empty clusters
    if not clusters:
        return ClusterSummaryResponse(
            request_id=payload.request_id,
            summary_type="cluster_summary",
            cluster_count=0,
            clusters=[],
            processed_at=datetime.utcnow().isoformat(),
        )

    results: List[ClusterInfo] = []

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_urls = cluster.get("article_urls", [])

        # Skip if no articles in cluster
        if not article_urls:
            continue

        # ---- Combine article texts for this cluster ----
        cluster_texts = [
            a["text"]
            for a in article_list_for_clustering
            if a["url"] in article_urls
        ]
        combined_text = " ".join(cluster_texts).strip()

        # Skip if no text content
        if not combined_text:
            continue

        # Get articles for this cluster first
        articles_in_cluster = [
            article_map[url]
            for url in article_urls 
            if url in article_map
        ]

        # Skip if no articles found in map
        if not articles_in_cluster:
            continue

        # ---- Generate cluster summary ----
        cluster_summary = summarize_cluster_with_llama(
            text=combined_text,
            language="en",
        )

         # ---- Generate cluster topics  ----
        subcategory = generate_cluster_topic_label(
            cluster_summary=cluster_summary,
            max_words=4,
        )

        # ---- Assign fixed category label using LLaMA ----
        category = generate_cluster_label_with_llama(
            cluster_summary=cluster_summary,
            article_count=len(articles_in_cluster),
            use_lda=True, 
            is_noise_cluster=cluster_id == -1, # noise clusters are always assigned to General News
        )

        # ---- LDA keywords ----
        try:
            # Convert Pydantic Article objects to dictionaries for LDA function
            articles_as_dicts = [
                {
                    "id": art.url,
                    "title": art.title,
                    "body": art.body,
                }
                for art in articles_in_cluster
            ]
            lda_result = generate_lda_labels_for_cluster(
                cluster={
                    "cluster_id": cluster_id,
                    "articles": articles_as_dicts,
                },
                num_topics=3,
            )
            lda_keywords = lda_result.get("lda_labels", [])
        except Exception as e:
            # Log the exception for debugging
            import traceback
            print(f"LDA keyword extraction failed: {e}")
            print(traceback.format_exc())
            lda_keywords = []

        # ---- TF-IDF keywords ----
        try:
            tfidf_keywords = extract_tfidf_keywords(
                texts=[f"{a.title}. {a.body}" for a in articles_in_cluster],
                top_k=5,
            )
        except Exception:
            tfidf_keywords = []

        results.append(
            ClusterInfo(
                cluster_id=cluster_id,
                category=category, # one of the 5
                subcategory=subcategory, # LLaMA-generated cluster topic
                topic_summary=cluster_summary, # LLaMA-generated cluster summary
                articles=articles_in_cluster,
                article_count=len(articles_in_cluster),
                keywords={
                    "lda": lda_keywords,
                    "tfidf": tfidf_keywords,
                },
            )
        )

    return ClusterSummaryResponse(
        request_id=payload.request_id,
        summary_type="cluster_summary",
        cluster_count=len(results),
        clusters=results,
        processed_at=datetime.utcnow().isoformat(),
    )
