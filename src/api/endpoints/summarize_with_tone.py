from typing import List, Literal
from fastapi import APIRouter
from pydantic import BaseModel

from api.schemas import Article
from llm_engine.model_loader import get_summarizer_backend
from llm_engine.tone_rewriter_llama import rewrite_tone

Tone = Literal["neutral", "conversational", "concise", "formal", "liberal", "conservative"]


class SummarizeWithToneRequest(BaseModel):
    """Request model for summarizing articles with tone rewriting."""
    tone: Tone = "neutral"
    articles: List[Article]


class SummarizeWithToneResponse(BaseModel):
    """Response model for tone-rewritten summary."""
    tone: str
    rewritten_summary: str


router = APIRouter(tags=["summarization", "tone"])


@router.post("/summarize_with_tone", response_model=SummarizeWithToneResponse)
def summarize_with_tone_endpoint(payload: SummarizeWithToneRequest):
    """
    Summarize articles and rewrite the summary with the specified tone.
    
    Process:
    1. Combine all articles into a single text
    2. Generate a summary using the backend summarizer
    3. Rewrite the summary with the specified tone
    """
    # Combine article texts
    article_texts: List[str] = []
    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)
    
    combined_text = "\n\n".join(article_texts)
    
    # Generate initial summary using the backend
    backend = get_summarizer_backend()
    initial_summary = backend.summarize(
        text=combined_text,
        summary_length="medium",
        language="en",
    )
    
    # Rewrite summary with the specified tone
    rewritten_summary = rewrite_tone(
        text=initial_summary,
        tone=payload.tone,
        language="en",
    )
    
    return SummarizeWithToneResponse(
        tone=payload.tone,
        rewritten_summary=rewritten_summary,
    )
