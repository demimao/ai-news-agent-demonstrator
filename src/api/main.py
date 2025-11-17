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
from llm_engine.summarizer import hierarchical_summarize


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

        # STEP 1 — Clean HTML + normalize text
        cleaned_body = clean_text(art.body)

        # Normalize multiple spaces/newlines after cleaning
        cleaned_body = normalize_spacing(cleaned_body)

        # STEP 2 — Detect language and translate if needed
        # (Milestone 1 uses mock translator, MarianMT added in Milestone 2)
        # detected = detect_language(cleaned_body)

        # if detected != "en":
        if art.language != "en":
            cleaned_body = translate_text(cleaned_body, target_language="en")

        # STEP 3 — Include title to improve summarization context
        title_prefix = f"{art.title}. " if art.title else ""
        cleaned_articles.append(title_prefix + cleaned_body)

    # STEP 4 — Join all articles into one large document
    combined_text = " ".join(cleaned_articles)

    # STEP 5 — Hierarchical summarization
    final_summary = hierarchical_summarize(combined_text)

    # STEP 6 — Build response JSON for frontend/n8n/backend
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
