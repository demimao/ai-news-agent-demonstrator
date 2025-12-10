from llm_engine.model_loader import get_summarizer_backend
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from datetime import datetime
from api.schemas import Article
from llm_engine.acc_to_source import build_acc_to_source_summary

# Initialize FastAPI ap

class SummarizeBatchRequest(BaseModel):
    request_id: str
    filters_used: dict
    articles: List[Article]

class SummarizeBatchResponse(BaseModel):
    request_id: str
    summary_type: str = "batch_summary"
    filters_used: dict
    article_count: int
    model: str
    language: str
    final_summary: str
    summary_acc_to_source: str
    processed_at: str

router = APIRouter(tags=["summarization", "batch"])

@router.post("/summarize_batch", response_model=SummarizeBatchResponse)
def summarize_batch(payload: SummarizeBatchRequest):
    """
    Simplified multi-article summarization endpoint.
    - No tone rewriting
    - No clustering
    """

    # ---- Collect & merge article texts ----
    article_texts: List[str] = []
    for art in payload.articles:
        title_prefix = f"{art.title}. " if art.title else ""
        body_text = art.body or ""
        article_texts.append(title_prefix + body_text)

    combined_text = "\n\n".join(article_texts)

    # ---- Choose summarizer backend ----
    backend = get_summarizer_backend()

    # ---- Step 1: summarization ----
    final_summary = backend.summarize(
        text=combined_text,
        language="en",
    )

    # ---- Step 2: According-to-source summary ----
    acc_to_source_summary = build_acc_to_source_summary(
        articles=payload.articles,
        full_summary=final_summary,
        max_sentences=2,
        top_k_sources=2,
    )

    # ---- Step 3: discover model name ----
    model_name = getattr(backend, "model_name", None)
    if not model_name and hasattr(backend, "get_model_name"):
        try:
            model_name = getattr(backend, "model_name", None)
        except Exception:
            model_name = "llm-backend"

    # ---- Step 4: return response ----
    return {
        "request_id": payload.request_id,
        "summary_type": "batch",
        "filters_used": payload.filters_used,
        "article_count": len(payload.articles),
        "language": "en",
        "model": model_name,
        "final_summary": final_summary,
        "summary_acc_to_source": acc_to_source_summary,
        "processed_at": datetime.utcnow().isoformat(),
    }
