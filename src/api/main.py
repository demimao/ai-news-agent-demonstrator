"""
main.py
========
Initializes FastAPI for the LLM Processing Pipeline.

Purpose
-------
This service exposes several summarization-related endpoints, including:

- /summarize_batch
    * Accepts a batch of articles from n8n or the crawler
    * Cleans HTML/content
    * Performs language detection + optional translation
    * Calls the LLM backend (BART or LLaMA via model_loader)
    * Returns a structured JSON multi-article summary

- /hierarchical_summary
    * Summarizes each article individually, then merges summaries

- /mega_summary, /mega_summary_v2
    * Experimental mega-summarization strategies for Milestone 1


Milestone 2 update
------------------
The /summarize_batch endpoint no longer calls the BART summarizer directly.
Instead, it uses the unified model_loader interface so that the backend
can be switched between:
    - BART (legacy baseline)
    - LLaMA (Ollama-based, deterministic)

Other endpoints still use the legacy BART-based summarizer for now
to minimize changes and keep behavior stable while LLaMA integration
is being developed.
"""

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Literal
from datetime import datetime
import re
import time

# Initialize FastAPI app
app = FastAPI(
    title="LLM Processing Pipeline API",
    # Increased timeout for large batch processing
    # Note: uvicorn timeout should also be increased when starting the server
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware to add keep-alive headers and handle long-running requests
@app.middleware("http")
async def timeout_middleware(request: Request, call_next):
    """Add headers to prevent connection timeouts for long-running requests."""
    start_time = time.time()
    
    # Add headers to keep connection alive
    response = await call_next(request)
    
    # Add keep-alive and timeout headers
    response.headers["Connection"] = "keep-alive"
    response.headers["Keep-Alive"] = "timeout=1800, max=1000"
    response.headers["X-Request-Id"] = getattr(request.state, "request_id", "unknown")
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    return response

# Health check endpoint - responds immediately
@app.get("/health")
async def health_check():
    """Health check endpoint that responds immediately."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "LLM Processing Pipeline API"
    }

# ------------------------------
# Imports from internal modules
# -----------------------------
from llm_engine.summarizer_bart import (
    hierarchical_summarize,
    mega_summary as create_mega,
    new_mega_summary,
)

# New unified model loader (BART <-> LLaMA adapter)
from llm_engine.model_loader import get_summarizer_backend
# Low-level LLaMA client (for /llama/generate)
from llm_engine import llama_client

# Clustering endpoints
from api.endpoints.summarize_batch import router as summarize_batch_router
from api.endpoints.cluster_summary import router as cluster_summary_router
from api.endpoints.summarize_clustered import router as summarize_clustered_router
from api.endpoints.summarize_with_style import router as summarize_with_style_router
from api.endpoints.topic_label import router as topic_label_router
from api.endpoints.keywords import router as keywords_router
from api.endpoints.category_label import router as category_label_router
from api.endpoints.cluster_incremental import router as cluster_incremental_router
from api.endpoints.cluster_maintenance import router as cluster_maintenance_router
from api.endpoints.cluster_stats import router as cluster_stats_router



# Include routers
app.include_router(summarize_batch_router)
app.include_router(cluster_summary_router)
app.include_router(summarize_clustered_router)
app.include_router(summarize_with_style_router)
app.include_router(topic_label_router)
app.include_router(keywords_router)
app.include_router(category_label_router)
app.include_router(cluster_incremental_router)
app.include_router(cluster_maintenance_router)
app.include_router(cluster_stats_router)


# ------------------------------
# Pydantic Models
# ------------------------------
# Article model moved to api.schemas to avoid circular imports
from api.schemas import Article


class BatchRequest(BaseModel):
    request_id: str
    filters_used: dict
    articles: List[Article]
    writing_style: Optional[
        Literal[
            "journalistic",
            "academic",
            "executive",
            "linkedin"
        ]
    ] = "journalistic"
    output_format: Optional[
        Literal[
            "paragraph",
            "bullet_points",
            "tldr",
            "sections"
        ]
    ] = "paragraph"


# ------------------------------
# Batch Summarization Endpoint
# ------------------------------

@app.post("/summarize_batch")
def summarize_batch(payload: BatchRequest, response: Response):
    """
    Endpoint called by n8n every ~5 minutes.
    Processes multiple articles → merged mega-summary.
    """
    
    # Send immediate acknowledgment headers to keep connection alive
    response.headers["X-Request-Id"] = payload.request_id
    response.headers["X-Status"] = "processing"
    response.headers["Connection"] = "keep-alive"

    article_texts: List[str] = []

    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)

    combined_text = "\n\n".join(article_texts)

    backend = get_summarizer_backend()

    # ---- Step 1: summarization ----
    final_summary = backend.summarize(
        text=combined_text,
        language="en",
    )

    # ---- Step 2: optional style and format rewriting ----
    if payload.writing_style or payload.output_format:
        from llm_engine.tone_rewriter_llama import rewrite_summary
        final_summary = rewrite_summary(
            text=final_summary,
            writing_style=payload.writing_style or "journalistic",
            output_format=payload.output_format or "paragraph",
            language="en",
        )

    # ---- Step 3: According to <source> summary ----
    # acc_to_source_summary = _build_acc_to_source_summary(
    #     articles=payload.articles,
    #     full_summary=final_summary,
    #     max_sentences=2,
    #     top_k_sources=2,
    # )

    # ---- Step 4: discover model name ----
    model_name = getattr(backend, "model_name", None)
    if not model_name and hasattr(backend, "get_model_name"):
        try:
            model_name = backend.get_model_name()
        except Exception:
            model_name = "llm-backend"

    # ---- Step 5: return response ----
    return {
        "request_id": payload.request_id,
        "summary_type": "batch_summary",
        "filters_used": payload.filters_used,
        "article_count": len(payload.articles),
        "model": model_name,
        "language": "en",
        "writing_style": payload.writing_style,
        "output_format": payload.output_format,
        "final_summary": final_summary,
        # "summary_acc_to_source": acc_to_source_summary,
        "processed_at": datetime.utcnow().isoformat(),
    }

# ------------------------------
# Tone Rewriting Endpoint (LLaMA)
# ------------------------------

from llm_engine.tone_rewriter_llama import rewrite_summary

class ToneRewriteRequest(BaseModel):
    """
    Request format for style and format rewriting.

    Example:
        {
            "text": "Original summary...",
            "writing_style": "journalistic",
            "output_format": "paragraph",
            "language": "en"
        }
    """
    text: str
    writing_style: Literal[
        "journalistic",
        "academic",
        "executive",
        "linkedin"
    ] = "journalistic"
    output_format: Literal[
        "paragraph",
        "bullet_points",
        "tldr",
        "sections"
    ] = "paragraph"
    language: Optional[str] = "en"
    max_tokens: Optional[int] = None


class ToneRewriteResponse(BaseModel):
    """
    Response format for rewritten tone text.
    """
    model: str
    writing_style: str
    output_format: str
    rewritten_text: str


@app.post("/llama/rewrite_tone", response_model=ToneRewriteResponse)
def llama_rewrite_tone(payload: ToneRewriteRequest) -> ToneRewriteResponse:
    """
    Rewrites a summary/article into a different editorial tone (e.g. liberal, conservative).

    This is a post-processing operation — it does NOT change the summarization backend.
    """
    rewritten = rewrite_summary(
        text=payload.text,
        writing_style=payload.writing_style,
        output_format=payload.output_format,
        language=payload.language or "en",
        max_tokens=payload.max_tokens,
    )

    model_name = llama_client.get_model_name()

    return ToneRewriteResponse(
        model=model_name,
        writing_style=payload.writing_style,
        output_format=payload.output_format,
        rewritten_text=rewritten,
    )


# ------------------------------
# Please don't change below! Legacy BART-based Endpoints (Milestone 1 compatibility)
# ------------------------------

@app.post("/hierarchical_summary")
def hierarchical_summary_endpoint(payload: BatchRequest):
    """
    Accepts the SAME structure as summarize_batch but:
    - Summarizes each article individually (using legacy BART backend)
    - Combines those summaries into one mega-summary

    This is equivalent to:
    run_summarizer_demo() in API form.

    NOTE:
    -----
    This endpoint still uses the original BART-based summarizer to keep
    behavior stable while LLaMA integration is rolled out incrementally.
    """
    per_article_summaries: List[str] = []

    for art in payload.articles:
        # Use article body directly (crawler provides clean data)
        text = art.body or ""
        if art.title:
            text = f"{art.title}. {text}".strip()
            
        summary = hierarchical_summarize(text)
        per_article_summaries.append(summary)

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
        "model": "bart-large-cnn",  # still using BART here
        "language": "en",
        "final_summary": mega,
        "processed_at": datetime.utcnow().isoformat(),
    }


# ------------------------------
# Mega combined summary endpoint
# ------------------------------

@app.post("/mega_summary")
def mega_summary_endpoint(payload: BatchRequest):
    """
    Improved mega summary:
    short per-article summaries → mega summary.

    NOTE:
    -----
    This endpoint currently uses the BART-based hierarchical_summarize
    and mega_summary helper (legacy Milestone 1 behavior).
    """
    per_article_summaries: List[str] = []

    for art in payload.articles:
        # Use article body directly (crawler provides clean data)
        text = art.body or ""
        if art.title:
            text = f"{art.title}. {text}".strip()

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
        "processed_at": datetime.utcnow().isoformat(),
    }


@app.post("/mega_summary_v2")
def mega_summary_v2_endpoint(payload: BatchRequest):
    """
    Variant of mega summary endpoint.

    Steps:
    - Summarize each article individually (short summary)
    - Concatenate all short summaries into a long text
    - Return the concatenation as the "new mega summary"

    NOTE:
    -----
    This endpoint is also still using the legacy BART-based summarizer.
    """
    per_article_summaries: List[str] = []

    for art in payload.articles:
        # Use article body directly (crawler provides clean data)
        text = art.body or ""
        if art.title:
            text = f"{art.title}. {text}".strip()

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
        "processed_at": datetime.utcnow().isoformat(),
    }

