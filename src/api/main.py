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
        "model": "MockModel-v1",
        "processed_at": datetime.utcnow().isoformat()
    }
