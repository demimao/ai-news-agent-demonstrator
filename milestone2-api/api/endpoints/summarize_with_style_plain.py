"""
summarize_with_style_plain.py
=============================

Lightweight endpoint for styling cluster/mega summaries.

Purpose
-------
Accepts a summary text (cluster or mega summary) and applies styling:
- Writing style (journalistic, academic, executive, linkedin)
- Output format (paragraph, bullet_points, tldr, sections)
- Institutional tone (boolean)

Returns the styled summary directly to n8n.
"""

from typing import Literal, Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime

from llm_engine.tone_rewriter_llama_plain import rewrite_summary_plain  # type: ignore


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


class StyleSummaryRequest(BaseModel):
    """Minimal request for styling summaries."""
    request_id: str
    summary: str  # Cluster or mega summary text to style
    writing_style: Optional[WritingStyle] = None  # Optional writing style
    output_format: Optional[OutputFormat] = None  # Optional output format
    institutional: bool = False  # Institutional tone (boolean, frontend uses as switch)
    article_ids: Optional[List[str]] = None  # Optional: Article IDs associated with summary


class StyleSummaryResponse(BaseModel):
    """Minimal response with styled summary."""
    request_id: str
    styled_summary: str  # Styled summary text
    writing_style: Optional[str] = None  # Writing style applied (if any)
    output_format: Optional[str] = None  # Output format applied (if any)
    institutional: bool  # Whether institutional tone was applied
    article_ids: Optional[List[str]] = None  # Article IDs if provided
    processed_at: str


router = APIRouter(tags=["summarization", "style"])


@router.post("/summarize_with_style_plain", response_model=StyleSummaryResponse)
def style_summary_endpoint(payload: StyleSummaryRequest):
    """
    Style a cluster or mega summary with requested writing style, output format, and tone.
    
    Processing Steps
    ----------------
    1. Validate input (summary must not be empty)
    2. Apply styling using rewrite_summary_plain
    3. Return styled summary
    
    Constraints
    -----------
    - summary must not be empty
    - If no style/format/institutional=False, returns summary as-is
    - All styling parameters are optional
    
    Parameters
    ----------
    payload : StyleSummaryRequest
        Request containing summary text and styling parameters.
    
    Returns
    -------
    StyleSummaryResponse
        Styled summary with applied parameters.
    """
    
    # Validate input
    if not payload.summary or not payload.summary.strip():
        raise HTTPException(
            status_code=400,
            detail="summary cannot be empty"
        )
    
    # Determine editorial tone
    editorial_tone = "institutional" if payload.institutional else None
    
    # Style the summary
    try:
        styled_summary = rewrite_summary_plain(
            text=payload.summary.strip(),
            editorial_tone=editorial_tone,
            writing_style=payload.writing_style,
            output_format=payload.output_format,
            language="en",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Styling failed: {str(e)}"
        )
    
    return StyleSummaryResponse(
        request_id=payload.request_id,
        styled_summary=styled_summary,
        writing_style=payload.writing_style,
        output_format=payload.output_format,
        institutional=payload.institutional,
        article_ids=payload.article_ids,
        processed_at=datetime.utcnow().isoformat(),
    )
