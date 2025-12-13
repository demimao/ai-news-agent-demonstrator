"""
summarize_with_tone.py
=====================

Tone-based rewriting endpoint for summaries.

Purpose
-------
This endpoint generates a single base summary from a batch of articles and
then rewrites that summary into multiple editorial tones using LLaMA.

This endpoint is intentionally separated from clustering and category logic.
It operates purely as a **post-processing layer** on top of summarization.

Design Notes
------------
- No clustering is performed
- No topic categorization is performed
- No length control beyond the base summarization
- All tone rewrites are derived from the SAME base summary
- Output language is always English

This endpoint is primarily intended for:
- Frontend editorial tone selection (radio buttons / toggles)
- A/B comparison of writing styles
- UI previews without re-running summarization
"""

from typing import List, Literal, Optional
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.tone_rewriter_llama import rewrite_tone


Tone = Literal[
    "neutral",
    "conversational",
    "concise",
    "formal",
    "liberal",
    "conservative",
]


class ToneVersion(BaseModel):
    """
    A single tone-specific rewrite of the base summary.
    """
    tone: str
    rewritten_summary: str


class SummarizeWithToneRequest(BaseModel):
    """
    Request model for tone-based summarization.

    Notes:
    - Articles are summarized ONCE
    - Tone rewrites are applied as post-processing
    """
    tone: Tone = "conversational"
    articles: List[Article]
    additional_tones: Optional[List[Tone]] = None


class SummarizeWithToneResponse(BaseModel):
    """
    Response model containing the base summary and its tone variations.
    """
    initial_summary: str
    tone_versions: List[ToneVersion]


router = APIRouter(tags=["summarization", "tone"])


@router.post("/summarize_with_tone", response_model=SummarizeWithToneResponse)
def summarize_with_tone_endpoint(payload: SummarizeWithToneRequest):
    """
    Generate a base summary and rewrite it into multiple editorial tones.

    Processing Steps
    ----------------
    1. Concatenate all article texts
    2. Generate a single base summary using the LLM summarizer
    3. Rewrite the base summary into one or more editorial tones

    Tone Handling
    -------------
    - The requested tone is always generated
    - If additional_tones are provided, they are included
    - Otherwise, up to two default tones are added:
        * neutral
        * concise
    - Maximum of three tone versions per request

    Constraints
    -----------
    - No clustering
    - No category or mega summaries
    - No hierarchical summarization
    - No translation (English only)

    Intended Usage
    --------------
    - Frontend tone selection
    - Editorial style previews
    - Post-processing of summaries without recomputation

    Parameters
    ----------
    payload : SummarizeWithToneRequest
        Request containing articles and desired tone(s).

    Returns
    -------
    SummarizeWithToneResponse
        Base summary and multiple tone-specific rewrites.
    """

    # ---- Combine article texts ----
    article_texts: List[str] = []
    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)

    combined_text = "\n\n".join(article_texts)

    # ---- Generate base summary ----
    backend = get_summarizer_backend()
    initial_summary = backend.summarize(
        text=combined_text,
        summary_length="medium",
        language="en",
    )

    # ---- Determine tones to generate ----
    tones_to_generate: List[str] = [payload.tone]

    if payload.additional_tones:
        for t in payload.additional_tones:
            if t not in tones_to_generate:
                tones_to_generate.append(t)
    else:
        for default_tone in ["neutral", "concise"]:
            if default_tone not in tones_to_generate:
                tones_to_generate.append(default_tone)
            if len(tones_to_generate) >= 3:
                break

    # ---- Generate tone rewrites ----
    tone_versions: List[ToneVersion] = []
    for tone in tones_to_generate:
        rewritten_summary = rewrite_tone(
            text=initial_summary,
            tone=tone,
            language="en",
        )
        tone_versions.append(
            ToneVersion(
                tone=tone,
                rewritten_summary=rewritten_summary,
            )
        )

    return SummarizeWithToneResponse(
        initial_summary=initial_summary,
        tone_versions=tone_versions,
    )
