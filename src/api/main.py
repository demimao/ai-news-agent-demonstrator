"""
main.py
========
This module initializes the FastAPI application for the LLM Processing Pipeline. 
It exposes REST/HTTP endpoints such as `/summarize` for receiving article data,
triggering preprocessing, summarization, and postprocessing steps,
and returning structured JSON output for downstream systems (e.g., n8n, frontend).
This is used to test data exchange and integration before the AI model is added
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# Initialize FastAPI app
app = FastAPI(title="LLM Processing Pipeline API")

from preprocessing.cleaner import clean_text, normalize_spacing
from preprocessing.language_detect import detect_language
from preprocessing.translate import translate_text
from llm_engine.summarizer import hierarchical_summarize

# Represents a single article received from the crawler.
# The LLM pipeline will clean, translate (if required), and summarize these.
class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str
    source: Optional[str] = None
    published_at: Optional[str] = None

# Represents a batch summarization request sent by n8n.
# It contains filters, a request_id, and an array of articles.
class BatchRequest(BaseModel):
    request_id: str
    filters_used: dict # The frontend/n8n filters applied (24h, politics, etc.)
    articles: List[Article] # Array of Article objects

# Define expected input format
class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str

# Define POST endpoint for summarization
@app.post("/summarize_batch")
def summarize_batch(payload: BatchRequest):
    # Main endpoint for batch summarization.
    # This is what n8n will call every 5 minutes.
    
    # Preprocessing - clean every article's body text
    cleaned_articles = []

    for art in payload.articles:
        # Remove any leftover HTML, normalize spacing, etc.
        cleaned = clean_text(art.body)

        # Optional: translate German - English BEFORE summarizing
        # if art.language != "en":
        #     cleaned = translate_to_english(cleaned)

        cleaned_articles.append(cleaned)

    # Combine articles into a single long input text
    # The LLM will summarize all articles together
    combined_text = " ".join(cleaned_articles)

    # Run hierarchical summarization
    # This handles chunking + summarizing each chunk,
    # then summarizing the partial summaries.
    final_summary = hierarchical_summarize(combined_text)

    # Build response JSON for frontend/backend/n8n
    return {
        "request_id": payload.request_id,
        "summary_type": "batch_summary",              # indicates this is a merged multi-article summary
        "filters_used": payload.filters_used,
        "article_count": len(payload.articles),
        "model": "bart-large-cnn",                    # model metadata for reproducibility
        "language": "en",                             # output language
        "final_summary": final_summary,               # the merged mega-summary
        "processed_at": datetime.utcnow().isoformat() # timestamp for logs
    }