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

- /llama/generate
    * Low-level debugging endpoint
    * Sends a raw prompt to LLaMA (via llama_client / Ollama)
    * Useful for testing the LLaMA backend in isolation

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

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Literal
from datetime import datetime

# Initialize FastAPI app
app = FastAPI(title="LLM Processing Pipeline API")

# ------------------------------
# Imports from internal modules
# ------------------------------
from preprocessing.cleaner import clean_text, normalize_spacing
from preprocessing.language_detect import detect_language
from preprocessing.translate import translate_text

# Legacy BART-based summarization utilities (still used by some endpoints)
from llm_engine.summarizer import (
    hierarchical_summarize,
    hierarchical_summarize_summaries,
    mega_summary as create_mega,
    new_mega_summary,
)

# New unified model loader (BART <-> LLaMA adapter)
from llm_engine.model_loader import get_summarizer_backend

# Low-level LLaMA client (for /llama/generate)
from llm_engine import llama_client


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


# For /llama/generate endpoint
SummaryLengthLiteral = Literal["short", "medium", "long"]


class LlamaGenerateRequest(BaseModel):
    """
    Request body for /llama/generate.

    This is a low-level debugging endpoint that forwards the prompt
    more or less directly to LLaMA, with minimal processing.
    """
    prompt: str
    max_tokens: Optional[int] = None
    summary_length: Optional[SummaryLengthLiteral] = None


class LlamaGenerateResponse(BaseModel):
    """
    Response body for /llama/generate.

    Exposes:
    - model: which LLaMA model was used (e.g. llama3.2:3b)
    - used_summary_length: which preset was applied (if any)
    - max_tokens: final max_tokens value used for generation
    - response: raw text returned by LLaMA
    """
    model: str
    used_summary_length: Optional[SummaryLengthLiteral]
    max_tokens: int
    response: str


# ------------------------------
# Batch Summarization Endpoint
# ------------------------------

@app.post("/summarize_batch")
def summarize_batch(payload: BatchRequest):
    """
    Endpoint called by n8n every ~5 minutes.
    Processes multiple articles → merged mega-summary.

    Milestone 2 change:
    - Previously: directly called BART hierarchical_summarize()
    - Now: uses the unified model_loader backend so that we can
      switch between BART and LLaMA by configuration.
    """

    cleaned_articles: List[str] = []

    for art in payload.articles:
        # 1) Clean HTML + normalize text
        cleaned_body = clean_text(art.body)
        cleaned_body = normalize_spacing(cleaned_body)

        # 2) Language handling
        #    For Milestone 1/2 we assume:
        #      - input language field is provided by the crawler
        #      - we translate non-English content into English
        if art.language != "en":
            cleaned_body = translate_text(cleaned_body, target_language="en")

        # 3) Include the title to improve summarization context
        title_prefix = f"{art.title}. " if art.title else ""
        cleaned_articles.append(title_prefix + cleaned_body)

    # 4) Join all articles into one large document for batch-level summarization
    combined_text = " ".join(cleaned_articles)

    # 5) Select the summarization backend via model_loader
    #
    #    The backend is responsible for:
    #    - Using BART or LLaMA depending on configuration
    #    - Applying hierarchical summarization if needed
    #    - Respecting summary_length presets (short/medium/long)
    #
    #    For now we use "medium" as the default summary length.
    backend = get_summarizer_backend()
    summary_length = "medium"  # TODO: wire this to request options in Milestone 2

    final_summary = backend.summarize(
        text=combined_text,
        summary_length=summary_length,
        language="en",
    )

    # 6) Try to expose the backend model name in the response if available.
    #    This is optional and depends on the backend implementation.
    model_name = getattr(backend, "model_name", None)
    if model_name is None and hasattr(backend, "get_model_name"):
        try:
            model_name = backend.get_model_name()
        except Exception:
            model_name = None
    if model_name is None:
        # Fallback if backend does not expose a model identifier
        model_name = "llm-backend"

    # 7) Build response JSON for frontend / n8n / evaluation
    return {
        "request_id": payload.request_id,
        "summary_type": "batch_summary",
        "filters_used": payload.filters_used,
        "article_count": len(payload.articles),
        "model": model_name,
        "language": "en",
        "final_summary": final_summary,
        "processed_at": datetime.utcnow().isoformat(),
    }


# ------------------------------
# Low-level LLaMA generate endpoint
# ------------------------------

@app.post("/llama/generate", response_model=LlamaGenerateResponse)
def llama_generate(payload: LlamaGenerateRequest) -> LlamaGenerateResponse:
    """
    Low-level LLaMA generation endpoint for debugging and local testing.

    This endpoint:
    - Forwards the raw prompt to LLaMA via llama_client
    - Optionally uses:
        * max_tokens (explicit)
        * summary_length preset (short/medium/long)
    - Returns the raw generated text plus metadata.

    It does NOT:
    - Clean HTML
    - Detect language
    - Perform hierarchical summarization

    It is meant for:
    - Verifying that Ollama and LLaMA are correctly configured
    - Inspecting deterministic generation behavior
    - Manually probing prompts during development
    """
    # Decide the effective max_tokens value (for transparency in the response)
    effective_max_tokens: Optional[int] = payload.max_tokens

    if effective_max_tokens is None and payload.summary_length is not None:
        # Look up the preset from llama_client
        preset = llama_client.get_summary_length_preset(payload.summary_length)
        effective_max_tokens = preset["max_tokens"]

    if effective_max_tokens is None:
        # Hard default if neither max_tokens nor summary_length is given
        effective_max_tokens = 512

    # Call LLaMA via the low-level client
    generated = llama_client.generate_raw(
        prompt=payload.prompt,
        max_tokens=effective_max_tokens,
        summary_length=payload.summary_length,
    )

    # Discover which model is currently active
    model_name = llama_client.get_model_name()

    return LlamaGenerateResponse(
        model=model_name,
        used_summary_length=payload.summary_length,
        max_tokens=effective_max_tokens,
        response=generated,
    )


# ------------------------------
# Mega hierarchical summary endpoint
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
        text = clean_text(art.body)
        text = normalize_spacing(text)

        # Auto language detection (best-effort)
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
        "processed_at": datetime.utcnow().isoformat(),
    }
