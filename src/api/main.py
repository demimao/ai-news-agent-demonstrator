"""
main.py
========
This module initializes the FastAPI application for the LLM Processing Pipeline. 
It exposes REST/HTTP endpoints such as `/summarize` for receiving article data,
triggering preprocessing, summarization, and postprocessing steps,
and returning structured JSON output for downstream systems (e.g., n8n, frontend).
This is used to test data exchange and integration before the AI model is added
"""

from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime

# Initialize FastAPI app
app = FastAPI(title="LLM Processing Pipeline Mock API")

# Define expected input format
class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str

# Define POST endpoint for summarization
@app.post("/summarize")
def summarize(article: Article):
    # Mock summarization logic (to be replaced with real model later)
    return {
        "id": article.id,
        "summary": f"This is a mock summary for: {article.title}",
        "language": article.language,
        "processed_at": datetime.utcnow().isoformat()
    }
