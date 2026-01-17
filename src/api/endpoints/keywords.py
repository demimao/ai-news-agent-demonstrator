"""
keywords.py
===========

Keywords extraction endpoint for generating LDA and TF-IDF keywords from articles.

Purpose
-------
This endpoint extracts keywords from articles using two methods:
- LDA (Latent Dirichlet Allocation): Topic modeling keywords
- TF-IDF (Term Frequency-Inverse Document Frequency): Statistical keyword extraction

Design Notes
------------
- Accepts a list of articles
- Returns both LDA and TF-IDF keywords
- Includes article IDs in response
- Can be used standalone or integrated into other endpoints
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.schemas import Article
from topic_labeling.lda_pipeline import generate_lda_labels_for_cluster
from topic_labeling.tfidf_pipeline import extract_tfidf_keywords


class KeywordsRequest(BaseModel):
    """Request model for keyword extraction."""
    request_id: str
    articles: List[Article]
    cluster_id: Optional[int] = None  # Optional: cluster ID if this is for a cluster
    # LDA parameters
    num_topics: int = 3  # Number of LDA topics to extract
    words_per_topic: int = 3  # Words per LDA topic
    # TF-IDF parameters
    top_k: int = 5  # Number of TF-IDF keywords to extract
    extract_lda: bool = True  # Whether to extract LDA keywords
    extract_tfidf: bool = True  # Whether to extract TF-IDF keywords


class KeywordsResponse(BaseModel):
    """Response model for keyword extraction."""
    request_id: str
    cluster_id: Optional[int] = None
    article_ids: List[str]  # List of article IDs processed
    article_count: int
    lda_keywords: Optional[List[str]] = None  # LDA topic labels (concatenated keywords per topic)
    lda_topics: Optional[List[Dict[str, Any]]] = None  # Detailed LDA topics with probabilities
    tfidf_keywords: Optional[List[str]] = None  # TF-IDF keywords
    processed_at: str


router = APIRouter(tags=["keywords"])


@router.post("/keywords", response_model=KeywordsResponse)
def keywords_endpoint(payload: KeywordsRequest):
    """
    Extract keywords from articles using LDA and/or TF-IDF.

    Processing Steps
    ----------------
    1. Validate input articles (must not be empty)
    2. Extract LDA keywords (if enabled)
    3. Extract TF-IDF keywords (if enabled)
    4. Return keywords with article IDs

    Constraints
    -----------
    - Articles must not be empty
    - At least one extraction method must be enabled
    - LDA requires at least 1 article
    - TF-IDF requires at least 1 article

    Intended Usage
    --------------
    - Standalone keyword extraction for clusters or articles
    - Integration into clustering pipelines
    - Keyword-based search and filtering
    - Topic discovery

    Parameters
    ----------
    payload : KeywordsRequest
        Request containing articles and extraction parameters.

    Returns
    -------
    KeywordsResponse
        Keywords (LDA and/or TF-IDF) with article IDs and metadata.
    """
    
    # Validate input
    if not payload.articles:
        raise HTTPException(
            status_code=400,
            detail="Articles list cannot be empty"
        )
    
    if not payload.extract_lda and not payload.extract_tfidf:
        raise HTTPException(
            status_code=400,
            detail="At least one extraction method (LDA or TF-IDF) must be enabled"
        )
    
    if payload.num_topics < 1 or payload.num_topics > 10:
        raise HTTPException(
            status_code=400,
            detail="num_topics must be between 1 and 10"
        )
    
    if payload.top_k < 1 or payload.top_k > 50:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 50"
        )
    
    # Extract article IDs
    article_ids = [art.id for art in payload.articles]
    
    # Prepare articles as dicts for LDA
    articles_as_dicts = [
        {
            "id": art.id,
            "title": art.title,
            "body": art.body,
        }
        for art in payload.articles
    ]
    
    # Prepare article texts for TF-IDF
    article_texts = [f"{art.title}. {art.body}" for art in payload.articles]
    
    # Extract keywords
    lda_keywords = None
    lda_topics = None
    tfidf_keywords = None
    
    # Extract LDA keywords
    if payload.extract_lda:
        try:
            cluster_data = {
                "cluster_id": payload.cluster_id if payload.cluster_id is not None else 0,
                "articles": articles_as_dicts,
            }
            lda_result = generate_lda_labels_for_cluster(
                cluster=cluster_data,
                num_topics=payload.num_topics,
                words_per_topic=payload.words_per_topic,
            )
            lda_keywords = lda_result.get("lda_labels", [])
            lda_topics = lda_result.get("topics", [])
        except Exception as e:
            # Log error but don't fail the entire request
            print(f"[KEYWORDS] LDA extraction failed: {e}")
            lda_keywords = []
            lda_topics = []
    
    # Extract TF-IDF keywords
    if payload.extract_tfidf:
        try:
            tfidf_keywords = extract_tfidf_keywords(
                texts=article_texts,
                top_k=payload.top_k,
            )
        except Exception as e:
            # Log error but don't fail the entire request
            print(f"[KEYWORDS] TF-IDF extraction failed: {e}")
            tfidf_keywords = []
    
    return KeywordsResponse(
        request_id=payload.request_id,
        cluster_id=payload.cluster_id,
        article_ids=article_ids,
        article_count=len(payload.articles),
        lda_keywords=lda_keywords,
        lda_topics=lda_topics,
        tfidf_keywords=tfidf_keywords,
        processed_at=datetime.utcnow().isoformat(),
    )
