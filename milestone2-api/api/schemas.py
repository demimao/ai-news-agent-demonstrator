"""
api/schemas.py
==============
Shared Pydantic models for API requests and responses.
"""

from pydantic import BaseModel
from typing import Optional


class Article(BaseModel):
    """Article model used across multiple endpoints."""
    url: str
    title: str
    body: str
    language: str
    source: Optional[str] = None
    published_at: Optional[str] = None
