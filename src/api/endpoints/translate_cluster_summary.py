# api/endpoints/translate_cluster_summary.py

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from llm_engine.translate_en_to_de import translate_en_to_de

router = APIRouter(prefix="/translate", tags=["translation"])


class ClusterSummaryTranslateRequest(BaseModel):
    """
    Accepts the cluster summary JSON object.
    We only translate: cluster_summary.summary
    """
    payload: Dict[str, Any]


class ClusterSummaryTranslateResponse(BaseModel):
    payload: Dict[str, Any]


@router.post("/cluster_summary_de", response_model=ClusterSummaryTranslateResponse)
def translate_cluster_summary_de(req: ClusterSummaryTranslateRequest) -> ClusterSummaryTranslateResponse:
    data = dict(req.payload)

    cluster_summary = data.get("cluster_summary")
    if not isinstance(cluster_summary, dict):
        raise HTTPException(status_code=400, detail="Missing or invalid 'cluster_summary' object")

    summary = cluster_summary.get("summary", "")
    if not isinstance(summary, str) or not summary.strip():
        # If empty, just set empty string summary_de
        cluster_summary["summary_de"] = ""
        data["cluster_summary"] = cluster_summary
        return ClusterSummaryTranslateResponse(payload=data)

    # Translate and attach
    cluster_summary["summary_de"] = translate_en_to_de(summary)
    data["cluster_summary"] = cluster_summary

    return ClusterSummaryTranslateResponse(payload=data)
