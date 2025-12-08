# SBERT sentence embeddings
"""
embedder.py
===========
SBERT sentence embeddings for article clustering.
"""

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

# Cache the model to avoid reloading
_model_cache = None


def get_embeddings(texts: List[str]) -> np.ndarray:
    """
    Generate embeddings for a list of texts using SBERT.
    
    Parameters
    ----------
    texts : List[str]
        List of text strings to embed.
    
    Returns
    -------
    np.ndarray
        Array of shape (n_texts, embedding_dim) with embeddings.
    """
    global _model_cache
    
    if _model_cache is None:
        # Use MiniLM-L6-v2 for fast, lightweight embeddings
        _model_cache = SentenceTransformer('all-MiniLM-L6-v2')
    
    embeddings = _model_cache.encode(texts, show_progress_bar=False)
    return np.array(embeddings)