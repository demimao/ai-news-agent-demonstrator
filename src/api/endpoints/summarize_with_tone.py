from typing import List, Literal, Optional
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.tone_rewriter_llama import rewrite_tone

Tone = Literal["neutral", "conversational", "concise", "formal", "liberal", "conservative"]


class ToneVersion(BaseModel):
    """A single tone version of the summary."""
    tone: str
    rewritten_summary: str


class SummarizeWithToneRequest(BaseModel):
    """Request model for summarizing articles with tone rewriting."""
    tone: Tone = "conversational"
    articles: List[Article]
    # Optional: specify additional tones. If not provided, will use tone + 2 default tones
    additional_tones: Optional[List[Tone]] = None


class SummarizeWithToneResponse(BaseModel):
    """Response model with initial summary and multiple tone versions."""
    initial_summary: str
    tone_versions: List[ToneVersion]


router = APIRouter(tags=["summarization", "tone"])


@router.post("/summarize_with_tone", response_model=SummarizeWithToneResponse)
def summarize_with_tone_endpoint(payload: SummarizeWithToneRequest):
    """
    Summarize articles and rewrite the summary with multiple tones.
    
    Process:
    1. Combine all articles into a single text
    2. Generate an initial summary using the backend summarizer
    3. Rewrite the summary with the specified tone(s) (default: 2-3 tones)
    
    If additional_tones is not provided, will generate:
    - The requested tone
    - Plus 2 additional default tones (neutral and concise)
    """
    # Combine article texts
    article_texts: List[str] = []
    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)
    
    combined_text = "\n\n".join(article_texts)
    
    # Step 1: Generate initial summary using the backend
    backend = get_summarizer_backend()
    initial_summary = backend.summarize(
        text=combined_text,
        summary_length="medium",
        language="en",
    )
    
    # Step 2: Determine which tones to generate
    tones_to_generate: List[str] = [payload.tone]
    
    if payload.additional_tones:
        # Use provided additional tones (avoid duplicates)
        for tone in payload.additional_tones:
            if tone not in tones_to_generate:
                tones_to_generate.append(tone)
    else:
        # Default: add 2 additional tones (neutral and concise)
        default_tones: List[str] = ["neutral", "concise"]
        for tone in default_tones:
            if tone not in tones_to_generate:
                tones_to_generate.append(tone)
                if len(tones_to_generate) >= 3:  # Limit to 3 tones total
                    break
    
    # Step 3: Generate tone versions
    tone_versions: List[ToneVersion] = []
    for tone in tones_to_generate:
        rewritten_summary = rewrite_tone(
            text=initial_summary,
            tone=tone,
            language="en",
        )
        tone_versions.append(ToneVersion(
            tone=tone,
            rewritten_summary=rewritten_summary,
        ))
    
    return SummarizeWithToneResponse(
        initial_summary=initial_summary,
        tone_versions=tone_versions,
    )
