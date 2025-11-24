"""
main.py
========
Initializes FastAPI for the LLM Processing Pipeline.

This service exposes the /summarize_batch endpoint, which:
- Accepts a batch of articles from n8n or the crawler
- Cleans HTML/content
- Performs language detection + optional translation
- Runs hierarchical summarization over all articles
- Returns a structured JSON multi-article summary

Used for Milestone 1 integration testing.
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# Initialize FastAPI app
app = FastAPI(title="LLM Processing Pipeline API")

# ------------------------------
# Imports from internal modules
# ------------------------------
from preprocessing.cleaner import clean_text, normalize_spacing
from preprocessing.language_detect import detect_language
from preprocessing.translate import translate_text
from llm_engine.summarizer import (
    hierarchical_summarize,
    hierarchical_summarize_summaries,
    summarize_text,
    mega_summary as create_mega,
    new_mega_summary
)


# ------------------------------
# Pydantic Models
# ------------------------------

class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str
    source: Optional[str] = None
    published_at: Optional[str] = None


class BatchRequest(BaseModel):
    request_id: str
    filters_used: dict
    articles: List[Article]


# ------------------------------
# Batch Summarization Endpoint
# ------------------------------

@app.post("/summarize_batch")
def summarize_batch(payload: BatchRequest):
    """
    Endpoint called by n8n every ~5 minutes.
    Processes multiple articles → merged mega-summary.
    """

    cleaned_articles = []

    for art in payload.articles:

        # Clean HTML + normalize text
        cleaned_body = clean_text(art.body)

        # Normalize multiple spaces/newlines after cleaning
        cleaned_body = normalize_spacing(cleaned_body)

        # Detect language and translate if needed
        # (Milestone 1 uses mock translator, MarianMT added in Milestone 2)
        # detected = detect_language(cleaned_body)

        # if detected != "en":
        if art.language != "en":
            cleaned_body = translate_text(cleaned_body, target_language="en")

        # Include title to improve summarization context
        title_prefix = f"{art.title}. " if art.title else ""
        cleaned_articles.append(title_prefix + cleaned_body)

    # Join all articles into one large document
    combined_text = " ".join(cleaned_articles)

    # Hierarchical summarization
    final_summary = hierarchical_summarize(combined_text)

    # Build response JSON for frontend/n8n/backend
    return {
        "request_id": payload.request_id,
        "summary_type": "batch_summary",
        "filters_used": payload.filters_used,
        "article_count": len(payload.articles),
        "model": "bart-large-cnn",
        "language": "en",
        "final_summary": final_summary,
        "processed_at": datetime.utcnow().isoformat()
    }



# ------------------------------
# Mega hierarchical summary endpoint
# ------------------------------

@app.post("/hierarchical_summary")
def hierarchical_summary_endpoint(payload: BatchRequest):
    """
    Accepts the SAME structure as summarize_batch but:
    - Summarizes each article individually
    - Combines those summaries into one mega-summary

    This is equivalent to:
    run_summarizer_demo() in API form
    """

    per_article_summaries = []

    for art in payload.articles:

        text = clean_text(art.body)
        text = normalize_spacing(text)

        # auto language detection (optional)
        try:
            lang = detect_language(text)
        except Exception:
            lang = art.language or "en"

        if lang != "en":
            text = translate_text(text, target_language="en")

        summary = hierarchical_summarize(text)
        per_article_summaries.append(summary)

    mega = hierarchical_summarize_summaries(
        per_article_summaries,
        max_words=800,
        overlap_words=120,
        final_min_length=300,
        final_max_length=1200,
    )

    return {
        "request_id": payload.request_id,
        "summary_type": "mega_summary",
        "filters_used": payload.filters_used or {},
        "article_count": len(payload.articles),
        "model": "bart-large-cnn",
        "language": "en",
        "final_summary": mega,
        "processed_at": datetime.utcnow().isoformat()
    }


# ------------------------------
# Mega combined summary endpoint
# ------------------------------
@app.post("/mega_summary")
def mega_summary_endpoint(payload: BatchRequest):
    """
    Improved mega summary:
    short per-article summaries → mega summary.
    """

    per_article_summaries = []

    for art in payload.articles:
        text = clean_text(art.body)
        text = normalize_spacing(text)

        lang = art.language or "en"
        if lang != "en":
            text = translate_text(text, target_language="en")

        short_summary = hierarchical_summarize(text)
        per_article_summaries.append(short_summary)

    mega = create_mega(
        per_article_summaries,
        per_article_min=60,
        per_article_max=150,
        final_min=250, 
        final_max=450,
    )

    return {
        "request_id": payload.request_id,
        "summary_type": "mega_summary",
        "filters_used": payload.filters_used or {},
        "article_count": len(payload.articles),
        "model": "bart-large-cnn",
        "language": "en",
        "final_summary": mega,
        "processed_at": datetime.utcnow().isoformat()
    }

@app.post("/mega_summary_v2")
def mega_summary_v2_endpoint(payload: BatchRequest):

    per_article_summaries = []

    for art in payload.articles:
        text = clean_text(art.body)
        text = normalize_spacing(text)

        lang = art.language or "en"
        if lang != "en":
            text = translate_text(text, target_language="en")

        short_summary = hierarchical_summarize(text)
        per_article_summaries.append(short_summary)

    final_output = new_mega_summary(
        per_article_summaries,
        per_article_min=40,
        per_article_max=60,
    )

    return {
        "request_id": payload.request_id,
        "summary_type": "new_mega_summary",
        "filters_used": payload.filters_used or {},
        "article_count": len(payload.articles),
        "model": "bart-large-cnn",
        "language": "en",
        "final_summary": final_output,
        "processed_at": datetime.utcnow().isoformat()
    }
