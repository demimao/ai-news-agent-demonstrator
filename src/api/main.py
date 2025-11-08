"""
main.py
========
This module initializes the FastAPI application for the LLM Processing Pipeline. 
It exposes REST endpoints such as `/summarize` for receiving article data,
triggering preprocessing, summarization, and postprocessing steps,
and returning structured JSON output for downstream systems (e.g., n8n, frontend).
"""

from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime

app = FastAPI(title="LLM Processing Pipeline Mock API")

class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str

@app.post("/summarize")
def summarize(article: Article):
    # Mock summarization
    return {
        "id": article.id,
        "summary": f"This is a mock summary for: {article.title}",
        "language": article.language,
        "processed_at": datetime.utcnow().isoformat()
    }
