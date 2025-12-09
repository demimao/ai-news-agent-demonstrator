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
import re

# Initialize FastAPI app
app = FastAPI(title="LLM Processing Pipeline API")

# ------------------------------
# Imports from internal modules
# -----------------------------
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

# Clustering endpoints
from api.endpoints.summarize_batch import router as summarize_batch_router
from api.endpoints.hierarchical_summary import router as hierarchical_summary_router
from api.endpoints.cluster_articles import router as cluster_articles_router
from api.endpoints.cluster_summary import router as cluster_summary_router
from api.endpoints.summarize_clustered import router as summarize_clustered_router
from api.endpoints.summarize_with_tone import router as summarize_with_tone_router



# Include routers
app.include_router(summarize_batch_router)
app.include_router(hierarchical_summary_router)
app.include_router(cluster_summary_router)
app.include_router(cluster_articles_router)
app.include_router(summarize_clustered_router)
app.include_router(summarize_with_tone_router)


# ------------------------------
# Pydantic Models
# ------------------------------
# Article model moved to api.schemas to avoid circular imports
from api.schemas import Article


class BatchRequest(BaseModel):
    request_id: str
    filters_used: dict
    articles: List[Article]
    tone: Optional[
        Literal[
            "neutral",
            "conversational",
            "concise",
            "formal",
            "liberal",
            "conservative"
        ]
    ] = "neutral"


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

def _build_acc_to_source_summary(
    articles: List[Article],
    full_summary: str,
    max_sentences: int = 2,
    top_k_sources: int = 2,
) -> str:
    """
    Build a short 'According to <source> ...' style summary as a
    rule-based post-processing step.

    Steps:
    1) Collect Article.source for all articles in the batch.
    2) Count frequency of each source; pick the top_k most frequent.
    3) Build a tagline:
         - No sources -> "According to multiple sources, "
         - 1 source   -> "According to X, "
         - 2 sources  -> "According to X and Y, "
         - >2 distinct sources but we only show top_k:
               "According to X, Y, and others, "
    4) Take the first `max_sentences` sentences from full_summary.
    5) Return: tagline + short summary body.

    If full_summary is empty, returns "".
    """
    full_summary = (full_summary or "").strip()
    if not full_summary:
        return ""

    # --- step 1 & 2: source frequency counting ---
    counts = {}
    for art in articles:
        src = (art.source or "").strip()
        if not src:
            continue
        counts[src] = counts.get(src, 0) + 1

    distinct_source_count = len(counts)

    if counts:
        sorted_sources = sorted(counts.items(), key=lambda kv: -kv[1])
        top_sources = [src for src, _ in sorted_sources[:top_k_sources]]
    else:
        top_sources = []

    # --- step 3: build tagline ---
    if not top_sources:
        tagline = "According to multiple sources, "
    elif len(top_sources) == 1:
        tagline = f"According to {top_sources[0]}, "
    else:
        # len(top_sources) >= 2
        if distinct_source_count <= top_k_sources:
            # exactly the sources we show
            tagline = f"According to {top_sources[0]} and {top_sources[1]}, "
        else:
            # there are more sources than we display
            tagline = f"According to {top_sources[0]}, {top_sources[1]}, and others, "

    # --- step 4: extract first N sentences from the full summary ---
    sentences = re.split(r'(?<=[.!?])\s+', full_summary)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return ""

    short_body = " ".join(sentences[:max_sentences]).strip()
    if not short_body:
        return ""

    # --- step 5: combine ---
    return f"{tagline}{short_body}"


# ------------------------------
# Batch Summarization Endpoint
# ------------------------------

@app.post("/summarize_batch")
def summarize_batch(payload: BatchRequest):
    """
    Endpoint called by n8n every ~5 minutes.
    Processes multiple articles → merged mega-summary.
    """

    article_texts: List[str] = []

    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)

    combined_text = "\n\n".join(article_texts)

    backend = get_summarizer_backend()
    summary_length = "medium"

    # ---- Step 1: summarization ----
    final_summary = backend.summarize(
        text=combined_text,
        summary_length=summary_length,
        language="en",
    )

    # ---- Step 2: optional tone rewriting ----
    if payload.tone and payload.tone != "neutral":
        from llm_engine.tone_rewriter_llama import rewrite_tone
        final_summary = rewrite_tone(
            text=final_summary,
            tone=payload.tone,
            language="en",
        )

    # ---- Step 3: According to <source> summary ----
    acc_to_source_summary = _build_acc_to_source_summary(
        articles=payload.articles,
        full_summary=final_summary,
        max_sentences=2,
        top_k_sources=2,
    )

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
        "tone": payload.tone,
        "final_summary": final_summary,
        "summary_acc_to_source": acc_to_source_summary,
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

# ------------------------------
# Tone Rewriting Endpoint (LLaMA)
# ------------------------------

from llm_engine.tone_rewriter_llama import rewrite_tone

class ToneRewriteRequest(BaseModel):
    """
    Request format for tone rewriting.

    Example:
        {
            "text": "Original summary...",
            "tone": "liberal",
            "language": "en"
        }
    """
    text: str
    tone: Literal[
        "neutral",
        "conversational",
        "concise",
        "formal",
        "liberal",
        "conservative",
    ] = "neutral"
    language: Optional[str] = "en"
    max_tokens: Optional[int] = None


class ToneRewriteResponse(BaseModel):
    """
    Response format for rewritten tone text.
    """
    model: str
    tone: str
    rewritten_text: str


@app.post("/llama/rewrite_tone", response_model=ToneRewriteResponse)
def llama_rewrite_tone(payload: ToneRewriteRequest) -> ToneRewriteResponse:
    """
    Rewrites a summary/article into a different editorial tone (e.g. liberal, conservative).

    This is a post-processing operation — it does NOT change the summarization backend.
    """
    rewritten = rewrite_tone(
        text=payload.text,
        tone=payload.tone,
        language=payload.language or "en",
        max_tokens=payload.max_tokens,
    )

    model_name = llama_client.get_model_name()

    return ToneRewriteResponse(
        model=model_name,
        tone=payload.tone,
        rewritten_text=rewritten,
    )
