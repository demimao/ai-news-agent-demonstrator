"""
evaluate_mega.py
================

Lightweight endpoint for evaluating mega summaries.

Purpose
-------
Evaluates mega summaries using LLM judges (Qwen, Mistral, Gemma).
Returns 4 metrics: coherence, consistency, relevance, fluency (1-5 scale).

Minimal Request Format
----------------------
- mega_summary: Mega summary text (string)
- cluster_summaries: Dict of cluster_id -> summary text
- Optional: model
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional, Literal, Any, List, Tuple
from datetime import datetime

from src.evaluation.llm_judge import (
    judge_with_qwen,
    judge_with_mistral,
    judge_with_gemma,
)


router = APIRouter(tags=["evaluation", "mega"])

# Default fallback scores (when all judges fail)
DEFAULT_FALLBACK_MEAN = {
    "coherence": 3.0,
    "consistency": 3.0,
    "relevance": 3.0,
    "fluency": 3.0,
}


def _get_judge_fn(model: str):
    """Get judge function for model name."""
    model_lower = model.lower().strip()
    if model_lower == "qwen":
        return judge_with_qwen
    elif model_lower == "mistral":
        return judge_with_mistral
    elif model_lower == "gemma":
        return judge_with_gemma
    else:
        raise ValueError(f"Unknown model: {model}. Must be one of: qwen, mistral, gemma")


def _aggregate_scores(
    results: List[Dict[str, Any]],
    drop_fallbacks: bool = True,
) -> Tuple[Dict[str, float], int, str, List[str]]:
    """
    Aggregate scores across multiple judge results with automatic fallback.
    
    Behavior:
    - If 1-2 judges succeed → partial aggregation (average of successful judges)
    - If all 3 judges fail → automatic fallback to default scores (3.0 for all metrics)
    - Always returns scores (never None)
    
    Returns:
        (aggregated_scores, num_used, overall_status, error_reasons)
    """
    metrics = ["coherence", "consistency", "relevance", "fluency"]
    used_results = []
    error_reasons = []
    
    for result in results:
        status = result.get("status", "").lower()
        if status == "failed":
            error_reasons.append(f"{result.get('model', 'unknown')}: {result.get('error', 'Unknown error')}")
            continue
        
        if drop_fallbacks and status == "fallback":
            continue
        
        if result.get("scores"):
            used_results.append(result)
    
    if not used_results:
        # All judges failed or were fallbacks → automatic fallback to default scores (3.0 for all metrics)
        return DEFAULT_FALLBACK_MEAN, 0, "fallback", error_reasons
    
    # Calculate mean scores from successful judges (partial aggregation)
    aggregated = {}
    for metric in metrics:
        values = [float(r["scores"][metric]) for r in used_results if r.get("scores")]
        if values:
            aggregated[metric] = round(sum(values) / len(values), 2)
        else:
            aggregated[metric] = DEFAULT_FALLBACK_MEAN[metric]
    
    # Determine overall status
    if len(used_results) == len(results):
        overall_status = "success"  # All 3 judges succeeded
    elif len(used_results) > 0:
        overall_status = "partial"  # 1-2 judges succeeded, automatic partial aggregation
    else:
        overall_status = "fallback"  # All failed, automatic fallback
    
    return aggregated, len(used_results), overall_status, error_reasons


class EvaluateMegaRequest(BaseModel):
    """Minimal request for mega summary evaluation."""
    request_id: str
    mega_summary: str  # Mega summary text to evaluate
    cluster_summaries: Dict[str, str]  # Dict: cluster_id -> summary_text (min 1)
    drop_fallbacks: bool = True  # Exclude fallback judges from aggregation
    cluster_article_ids: Optional[Dict[str, List[str]]] = None  # Optional: Map cluster_id -> article_ids


class JudgeResult(BaseModel):
    """Result from a single judge model."""
    model: str
    status: str  # "success" | "repaired" | "fallback"
    scores: Optional[Dict[str, int]] = None
    error: Optional[str] = None


class EvaluateMegaResponse(BaseModel):
    """Minimal response for mega evaluation."""
    request_id: str
    status: str  # "success" | "partial" | "fallback"
    num_judges_used: int  # Number of judges used in aggregation (0-3)
    scores: Dict[str, float]  # Averaged scores (always present: aggregated or fallback 3.0)
    individual_results: List[JudgeResult]  # Per-judge results (always 3 judges)
    error_reasons: Optional[List[str]] = None  # List of error messages from failed judges
    cluster_article_ids: Optional[Dict[str, List[str]]] = None  # Cluster article IDs if provided
    processed_at: str


@router.post("/evaluate_mega", response_model=EvaluateMegaResponse)
def evaluate_mega_endpoint(payload: EvaluateMegaRequest):
    """
    Evaluate a mega summary using all 3 LLM judges (qwen, mistral, gemma).
    
    Processing Steps
    ----------------
    1. Validate input (mega_summary and cluster_summaries must not be empty)
    2. Call all 3 judges (qwen, mistral, gemma) in parallel
    3. Aggregate scores across successful judges
    4. Return averaged scores and individual judge results
    
    Metrics (1-5 scale)
    --------------------
    - coherence: Logical flow and structure across clusters
    - consistency: Factual consistency with cluster summaries
    - relevance: Relevance to cluster summaries
    - fluency: Language quality and readability
    
    Constraints
    -----------
    - mega_summary must not be empty
    - cluster_summaries must have at least 1 cluster
    - Always uses all 3 judges: qwen, mistral, gemma
    
    Parameters
    ----------
    payload : EvaluateMegaRequest
        Request containing mega summary and cluster summaries.
    
    Returns
    -------
    EvaluateMegaResponse
        Aggregated evaluation scores and individual judge results.
    """
    
    # Validate input
    if not payload.mega_summary or not payload.mega_summary.strip():
        raise HTTPException(
            status_code=400,
            detail="mega_summary cannot be empty"
        )
    
    if not payload.cluster_summaries or len(payload.cluster_summaries) == 0:
        raise HTTPException(
            status_code=400,
            detail="cluster_summaries must contain at least 1 cluster"
        )
    
    # Filter empty summaries
    valid_clusters = {
        cluster_id: summary.strip()
        for cluster_id, summary in payload.cluster_summaries.items()
        if summary and summary.strip()
    }
    
    if not valid_clusters:
        raise HTTPException(
            status_code=400,
            detail="All cluster summaries are empty"
        )
    
    # Format record for evaluation service
    # Convert to format expected by evaluation_service: cluster_id -> {summary: "..."}
    cluster_summaries_formatted = {
        cluster_id: {"summary": summary}
        for cluster_id, summary in valid_clusters.items()
    }
    
    record: Dict[str, Any] = {
        "mega_summary": payload.mega_summary.strip(),
        "cluster_summaries": cluster_summaries_formatted,
    }
    
    # Always use all 3 judges: qwen, mistral, gemma
    models_to_use = ["qwen", "mistral", "gemma"]
    
    # Multi-model aggregation mode (always)
    try:
        # Format cluster summaries as source text
        source_parts = []
        for cluster_id, summary_obj in cluster_summaries_formatted.items():
            if isinstance(summary_obj, dict):
                cat = summary_obj.get("category", "")
                s = summary_obj.get("summary", "")
            else:
                cat, s = "", str(summary_obj)
            if s:
                header = f"[{cluster_id}]"
                if cat:
                    header += f" ({cat})"
                source_parts.append(f"{header}\n{s}")
        
        source_text = "\n\n---\n\n".join(source_parts)
        summary_text = payload.mega_summary.strip()
        
        judge_results = []
        for model_name in models_to_use:
            try:
                judge_fn = _get_judge_fn(model_name)
                result = judge_fn(
                    source_text=source_text,
                    summary_text=summary_text,
                    return_meta=True,  # Get status and debug info
                )
                
                judge_results.append({
                    "model": model_name,
                    "status": result.get("status", "unknown"),
                    "scores": result.get("scores"),
                    "error": result.get("error"),
                })
            except Exception as e:
                judge_results.append({
                    "model": model_name,
                    "status": "failed",
                    "scores": None,
                    "error": str(e),
                })
        
        # Aggregate scores
        aggregated_scores, num_used, overall_status, error_reasons = _aggregate_scores(
            judge_results,
            drop_fallbacks=payload.drop_fallbacks,
        )
        
        # Format individual results
        individual_results = [
            JudgeResult(
                model=r["model"],
                status=r.get("status", "unknown"),
                scores={k: int(v) for k, v in r["scores"].items()} if r.get("scores") else None,
                error=r.get("error"),
            )
            for r in judge_results
        ]
        
        return EvaluateMegaResponse(
            request_id=payload.request_id,
            status=overall_status,
            num_judges_used=num_used,
            scores=aggregated_scores,
            individual_results=individual_results,
            error_reasons=error_reasons if error_reasons else None,
            cluster_article_ids=payload.cluster_article_ids,
            processed_at=datetime.utcnow().isoformat(),
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(e)}"
        )
