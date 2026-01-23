"""
summarize_with_style_plain.py
=============================

Plain style and format rewriting endpoint for summaries.

Differences vs summarize_with_style.py
--------------------------------------
- No warnings in the response
- No LLM validation
- No auto-added default combinations
- writing_style and output_format are optional
- If nothing is selected (no style, no format, institutional=False), we return the base summary as-is
- Still: summarize ONCE, then post-process rewrites (no clustering, no categorization)
"""

from typing import List, Literal, Optional
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.tone_rewriter_llama_plain import rewrite_summary_plain


WritingStyle = Literal[
    "journalistic",
    "academic",
    "executive",
    "linkedin",
]

OutputFormat = Literal[
    "paragraph",
    "bullet_points",
    "tldr",
    "sections",
]


class StyleFormatVersionPlain(BaseModel):
    """
    A single style/format-specific rewrite of the base summary (plain, no warnings).
    """
    writing_style: Optional[str] = None
    output_format: Optional[str] = None
    rewritten_summary: str
    institutional: bool


class StyleFormatComboPlain(BaseModel):
    """
    Optional additional combination.
    Each field is optional so the frontend can choose only one dimension.
    Examples:
      {"output_format": "bullet_points"}
      {"writing_style": "academic"}
      {"writing_style": "executive", "output_format": "sections"}
    """
    writing_style: Optional[WritingStyle] = None
    output_format: Optional[OutputFormat] = None


class SummarizeWithStylePlainRequest(BaseModel):
    """
    Request model for plain style/format post-processing.

    Notes:
    - Articles are summarized ONCE
    - Rewrites are post-processing only
    - No defaults are added automatically
    - Up to 3 total combinations (requested + additional)
    """
    writing_style: Optional[WritingStyle] = None
    output_format: Optional[OutputFormat] = None
    institutional: bool = False
    articles: List[Article]
    additional_combinations: Optional[List[StyleFormatComboPlain]] = None


class SummarizeWithStylePlainResponse(BaseModel):
    """
    Response model containing the base summary and its plain style/format variations.
    """
    article_ids: List[str]
    article_count: int
    initial_summary: str
    style_format_versions: List[StyleFormatVersionPlain]


router = APIRouter(tags=["summarization", "style"])


@router.post("/summarize_with_style_plain", response_model=SummarizeWithStylePlainResponse)
def summarize_with_style_plain_endpoint(payload: SummarizeWithStylePlainRequest):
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

    # ---- Determine combinations to generate (no auto-defaults) ----
    combinations_to_generate: List[dict] = [
        {
            "writing_style": payload.writing_style,
            "output_format": payload.output_format,
        }
    ]

    if payload.additional_combinations:
        for combo in payload.additional_combinations:
            writing_style = combo.writing_style
            output_format = combo.output_format

            combo_tuple = (writing_style, output_format)
            existing_tuples = [
                (c.get("writing_style"), c.get("output_format"))
                for c in combinations_to_generate
            ]
            if combo_tuple not in existing_tuples:
                combinations_to_generate.append(
                    {"writing_style": writing_style, "output_format": output_format}
                )

            if len(combinations_to_generate) >= 3:
                break

    # ---- editorial tone mapping (once per request) ----
    editorial_tone = "institutional" if payload.institutional else "neutral"

    # ---- Generate rewrites (plain) ----
    style_format_versions: List[StyleFormatVersionPlain] = []

    for combo in combinations_to_generate:
        rewritten_summary = rewrite_summary_plain(
            text=initial_summary,
            editorial_tone=editorial_tone if payload.institutional else None,
            writing_style=combo.get("writing_style"),
            output_format=combo.get("output_format"),
            language="en",
        )

        style_format_versions.append(
            StyleFormatVersionPlain(
                writing_style=combo.get("writing_style"),
                output_format=combo.get("output_format"),
                rewritten_summary=rewritten_summary,
                institutional=payload.institutional,
            )
        )

    return SummarizeWithStylePlainResponse(
        article_ids=[art.id for art in payload.articles],
        article_count=len(payload.articles),
        initial_summary=initial_summary,
        style_format_versions=style_format_versions,
    )
