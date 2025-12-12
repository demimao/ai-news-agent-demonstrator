"""
model_loader.py
================
Backend selector between BART (legacy) and LLaMA 3.

- get_summarizer_backend() returns one of them based on env vars.
"""

from __future__ import annotations

from typing import Literal
import os

# Legacy BART-based summarization module (Milestone 1)
from . import summarizer_bart

# New LLaMA-based summarization module (Milestone 2)
from . import summarizer_llama
from . import llama_client


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

SummaryLength = Literal["short", "medium", "long"]


# ---------------------------------------------------------------------------
# BART backend implementation (legacy)
# ---------------------------------------------------------------------------

class BartBackend:
    """Summarization backend using the legacy BART model."""

    # Underlying model name (used in API responses)
    model_name: str = "bart-large-cnn"

    def summarize(
        self,
        text: str,
        summary_length: SummaryLength = "medium",
        language: str = "en",
    ) -> str:
        """
        Summarize the given text using the existing hierarchical BART logic.
        summary_length and language are kept only for interface compatibility.
        """
        if not text.strip():
            return ""

        return summarizer_bart.hierarchical_summarize(
            text,
            max_words=800,
            overlap_words=120,
        )

    def get_model_name(self) -> str:
        return self.model_name


# ---------------------------------------------------------------------------
# LLaMA backend implementation (primary)
# ---------------------------------------------------------------------------

class LlamaBackend:
    """Summarization backend using LLaMA 3 via Ollama."""

    def summarize(
        self,
        text: str,
        summary_length: SummaryLength = "medium",  # ignored, kept for compatibility
        language: str = "en",
    ) -> str:
        """
        Summarize the given text using LLaMA 3.

        Non-cluster summaries ignore summary_length presets and rely on
        summarizer_llama.summarize_with_llama's max_tokens only.
        """
        if not text.strip():
            return ""

        return summarizer_llama.summarize_with_llama(
            text=text,
            language=language,
        )

    @property
    def model_name(self) -> str:
        """Active LLaMA model name as known by Ollama."""
        return llama_client.get_model_name()

    def get_model_name(self) -> str:
        return self.model_name


# ---------------------------------------------------------------------------
# Backend selector
# ---------------------------------------------------------------------------

def _resolve_backend_name() -> str:
    """
    Resolve which backend to use from environment variables.

    Priority:
    1. LLM_BACKEND
    2. SUMMARY_BACKEND
    3. Default: "llama"

    Allowed values (case-insensitive):
    - "bart"
    - "llama"
    """
    env_backend = (
        os.getenv("LLM_BACKEND")
        or os.getenv("SUMMARY_BACKEND")
        or "llama"
    )
    return env_backend.strip().lower()


def get_summarizer_backend():
    """
    Factory function that returns the active summarization backend.

    Returns
    -------
    Either a BartBackend or LlamaBackend instance, depending on env config.
    """
    backend_name = _resolve_backend_name()

    if backend_name == "bart":
        return BartBackend()

    # Default and recommended backend: LLaMA 3 via Ollama
    if backend_name == "llama":
        return LlamaBackend()

    # Fallback: unknown name → use LLaMA
    return LlamaBackend()
