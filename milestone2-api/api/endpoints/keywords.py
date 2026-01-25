"""
keywords.py
===========

Lightweight endpoint for extracting LDA and TF-IDF keywords from cluster/mega summaries.

Purpose
-------
Extracts keywords from summary text (cluster or mega summary) using:
- LDA (Latent Dirichlet Allocation): Topic modeling keywords
- TF-IDF (Term Frequency-Inverse Document Frequency): Statistical keyword extraction
"""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.topic_labeling.lda_pipeline import preprocess_text
from src.topic_labeling.tfidf_pipeline import extract_tfidf_keywords
from gensim import corpora, models
import re


class KeywordsRequest(BaseModel):
    """Minimal request for keyword extraction from summaries."""
    request_id: str
    summary: str  # Cluster or mega summary text
    extract_lda: bool = True  # Extract LDA keywords (default: true)
    extract_tfidf: bool = True  # Extract TF-IDF keywords (default: true)
    num_topics: int = 3  # Number of LDA topics (default: 3, range: 1-10)
    words_per_topic: int = 3  # Words per LDA topic (default: 3)
    top_k: int = 5  # Number of TF-IDF keywords (default: 5, range: 1-50)
    article_ids: Optional[List[str]] = None  # Optional: Article IDs associated with summary


class KeywordsResponse(BaseModel):
    """Minimal response for keyword extraction."""
    request_id: str
    lda_keywords: Optional[List[str]] = None  # LDA keywords (if extract_lda=true)
    tfidf_keywords: Optional[List[str]] = None  # TF-IDF keywords (if extract_tfidf=true)
    article_ids: Optional[List[str]] = None  # Article IDs if provided
    processed_at: str


router = APIRouter(tags=["keywords"])


def _extract_lda_keywords_from_text(
    text: str,
    num_topics: int = 3,
    words_per_topic: int = 3,
) -> List[str]:
    """
    Extract LDA keywords from a single summary text.
    
    Splits the text into sentences/paragraphs to create multiple documents for LDA.
    """
    if not text or not text.strip():
        return []
    
    # Split text into sentences/paragraphs for LDA (needs multiple documents)
    # Split by periods, newlines, or double newlines
    sentences = re.split(r'[.\n]+', text.strip())
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
    
    # If we have fewer than 2 sentences, duplicate the text to create multiple documents
    if len(sentences) < 2:
        sentences = [text.strip(), text.strip()]
    
    # Limit to reasonable number of sentences for LDA
    sentences = sentences[:20]
    
    # Preprocess each sentence
    processed_docs = [preprocess_text(s) for s in sentences]
    
    # Filter out empty documents
    processed_docs = [doc for doc in processed_docs if doc]
    
    if not processed_docs:
        return []
    
    # Create dictionary and corpus
    dictionary = corpora.Dictionary(processed_docs)
    corpus = [dictionary.doc2bow(doc) for doc in processed_docs]
    
    # Train LDA model
    try:
        lda_model = models.LdaModel(
            corpus=corpus,
            id2word=dictionary,
            num_topics=min(num_topics, len(processed_docs)),
            random_state=42,
            passes=10,
            alpha='auto',
            per_word_topics=True,
        )
        
        # Extract keywords from all topics
        keywords = []
        for topic_id in range(lda_model.num_topics):
            topic_words = lda_model.show_topic(topic_id, topn=words_per_topic)
            for word, _ in topic_words:
                if word not in keywords:
                    keywords.append(word)
                    if len(keywords) >= num_topics * words_per_topic:
                        break
            if len(keywords) >= num_topics * words_per_topic:
                break
        
        return keywords[:num_topics * words_per_topic]
    except Exception as e:
        # If LDA fails, return empty list
        print(f"[KEYWORDS] LDA extraction failed: {e}")
        return []


@router.post("/keywords", response_model=KeywordsResponse)
def keywords_endpoint(payload: KeywordsRequest):
    """
    Extract LDA and/or TF-IDF keywords from a cluster or mega summary.
    
    Processing Steps
    ----------------
    1. Validate input (summary must not be empty)
    2. Extract LDA keywords (if enabled) - splits summary into sentences for topic modeling
    3. Extract TF-IDF keywords (if enabled) - uses summary text directly
    4. Return keywords
    
    Constraints
    -----------
    - summary must not be empty
    - At least one extraction method must be enabled
    - LDA requires minimum text length (splits into sentences)
    - TF-IDF works with any text length
    
    Parameters
    ----------
    payload : KeywordsRequest
        Request containing summary text and extraction parameters.
    
    Returns
    -------
    KeywordsResponse
        LDA and/or TF-IDF keywords extracted from the summary.
    """
    
    # Validate input
    if not payload.summary or not payload.summary.strip():
        raise HTTPException(
            status_code=400,
            detail="summary cannot be empty"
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
    
    summary_text = payload.summary.strip()
    
    # Extract keywords
    lda_keywords = None
    tfidf_keywords = None
    
    # Extract LDA keywords
    if payload.extract_lda:
        try:
            lda_keywords = _extract_lda_keywords_from_text(
                text=summary_text,
                num_topics=payload.num_topics,
                words_per_topic=payload.words_per_topic,
            )
        except Exception as e:
            print(f"[KEYWORDS] LDA extraction failed: {e}")
            lda_keywords = []
    
    # Extract TF-IDF keywords
    if payload.extract_tfidf:
        try:
            # TF-IDF works with a list of texts, so we pass the summary as a single-item list
            tfidf_keywords = extract_tfidf_keywords(
                texts=[summary_text],
                top_k=payload.top_k,
            )
        except Exception as e:
            print(f"[KEYWORDS] TF-IDF extraction failed: {e}")
            tfidf_keywords = []
    
    return KeywordsResponse(
        request_id=payload.request_id,
        lda_keywords=lda_keywords if payload.extract_lda else None,
        tfidf_keywords=tfidf_keywords if payload.extract_tfidf else None,
        article_ids=payload.article_ids,
        processed_at=datetime.utcnow().isoformat(),
    )
