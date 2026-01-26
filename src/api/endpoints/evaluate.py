from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any, Dict, Literal

from src.evaluation.evaluation_service import evaluate_record

router = APIRouter()

class JudgeRequest(BaseModel):
    level: Literal["cluster", "mega"]
    model: Literal["qwen", "mistral", "gemma"]
    record: Dict[str, Any]

@router.post("/evaluation/judge")
def judge_summary(req: JudgeRequest):
    """
    Input: { level, model, record }
    Output: { status: success|failed, scores or error }
    """
    return evaluate_record(req.record, level=req.level, model=req.model)
