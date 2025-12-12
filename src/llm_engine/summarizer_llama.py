"""
summarizer_llama.py
====================
LLaMA-3 based summarization module for the LLM Processing Pipeline.

Summary of Changes (2025-12-11)
----------------------------
- NON-CLUSTER summarization no longer uses summary_length presets.
- Model freely generates summary text with only a max_tokens limit.
- Only CLUSTER summarization still uses dynamic length control
  (base_words + per_cluster * num_clusters).
- Prompts cleaned and simplified.
- Shorter, clearer architecture: General Summarization vs Cluster Summarization.
- Chunking logic simplified and centralized.
"""

from __future__ import annotations

from typing import List, Optional

from . import llama_client


# ---------------------------------------------------------------------------
# Length control utilities (CLUSTER ONLY)
# ---------------------------------------------------------------------------

def _compute_dynamic_target_words(num_clusters: Optional[int]) -> int:
    """
    Used ONLY for cluster summarization.

    target_words = base_words + per_cluster_words * num_clusters
    capped by max_words
    """
    cfg = llama_client.get_length_control_config()
    base = cfg["base_words"]
    per_cluster = cfg["per_cluster_words"]
    cap = cfg["max_words"]

    if not num_clusters or num_clusters <= 0:
        return int(min(500, cap))

    target = base + per_cluster * num_clusters
    return int(min(target, cap))


def _words_to_tokens(words: int) -> int:
    cfg = llama_client.get_length_control_config()
    return int(words * cfg["tokens_per_word"])


# ---------------------------------------------------------------------------
# Prompt construction (NON-CLUSTER)
# ---------------------------------------------------------------------------

def _build_prompt_general(text: str, language: str = "en") -> str:
    """
    A clean, simple prompt for general summarization with no fixed length.
    """
    return (
        "You are a news summarization assistant.\n"
        f"Write a single coherent summary in {language}.\n"
        "Write in continuous prose — no bullets, no markdown.\n"
        "Start directly with key information.\n"
        "Focus on the main facts, actors, locations, and events.\n"
        "Do NOT add information not present in the text.\n"
        "Maintain a neutral journalistic tone.\n\n"
        f"TEXT:\n{text}\n\nSUMMARY:"
    )


# ---------------------------------------------------------------------------
# Prompt construction (CLUSTER)
# ---------------------------------------------------------------------------

def _build_prompt_cluster(
    text: str,
    num_clusters: Optional[int],
    target_words: int,
    language: str = "en",
) -> str:

    cluster_note = (
        f"There are {num_clusters} distinct news topics. Cover each proportionally.\n"
        if num_clusters and num_clusters > 0
        else "The following text may contain multiple topics. Cover all major themes.\n"
    )

    return (
        "You are a professional news digest writer.\n"
        f"{cluster_note}"
        f"Write a single coherent summary in {language} of about {target_words} words.\n"
        "Avoid redundancy. Maintain a neutral journalistic tone.\n"
        "Do not invent any facts not supported by the text.\n\n"
        f"TEXT:\n{text}\n\nSUMMARY:"
    )


# ---------------------------------------------------------------------------
# Chunking logic
# ---------------------------------------------------------------------------

def chunk_text(
    text: str,
    max_words: Optional[int] = None,
    overlap_words: int = 200,
) -> List[str]:
    """
    Split long text into overlapping chunks so we don't exceed the model context.

    If max_words is not provided, it is derived from the model context size
    and a simple words-per-token heuristic.
    """
    words = text.split()
    n = len(words)

    if n == 0:
        return [""]

    if max_words is None:
        # Use ~80% of context for the input text and assume ~0.75 words/token.
        ctx_tokens = llama_client.get_context_tokens()
        approx_words = int(ctx_tokens * 0.8 * 0.75)
        max_words = max(1, approx_words)

    if n <= max_words:
        return [" ".join(words)]

    chunks: List[str] = []
    start = 0

    while start < n:
        end = min(start + max_words, n)
        chunks.append(" ".join(words[start:end]))

        if end == n:
            break

        start = max(0, end - overlap_words)

    return chunks


# ---------------------------------------------------------------------------
# General (NON-CLUSTER) summarization
# ---------------------------------------------------------------------------

def summarize_with_llama(
    text: str,
    language: str = "en",
    max_tokens: int = 450,   # ONLY constraint for non-cluster mode
) -> str:
    """
    Summarize any text using LLaMA (free-length summary).

    - No preset length buckets.
    - Only limit is max_tokens.
    - Automatically switches to hierarchical summarization
      if the text is long enough to require chunking.
    """
    if not text.strip():
        return ""

    chunks = chunk_text(text)

    # --------------- Single-shot -----------------
    if len(chunks) == 1:
        prompt = _build_prompt_general(text, language)
        return llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )

    # --------------- Hierarchical Summarization -----------------
    return hierarchical_summarize_llama(
        text=text,
        language=language,
        max_tokens=max_tokens,
    )


def hierarchical_summarize_llama(
    text: str,
    language: str = "en",
    max_tokens: int = 450,
) -> str:
    """
    Hierarchical summarization for non-cluster text.

    Always uses chunk_text() to decide splitting based on model context.
    """
    chunks = chunk_text(text)

    partials: List[str] = []
    for ch in chunks:
        prompt = _build_prompt_general(ch, language)
        partial = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )
        partials.append(partial)

    if len(partials) == 1:
        return partials[0]

    combined = " ".join(partials)

    final_prompt = _build_prompt_general(combined, language)
    return llama_client.generate_raw(
        prompt=final_prompt,
        max_tokens=max_tokens,
    )


# ---------------------------------------------------------------------------
# Cluster-based summarization (dynamic length)
# ---------------------------------------------------------------------------

def summarize_cluster_with_llama(
    text: str,
    num_clusters: Optional[int],
    language: str = "en",
) -> str:
    """
    Cluster-aware summarization with dynamic length control.

    Uses single-shot if the text fits in one chunk, otherwise a hierarchical
    two-level summary: per-chunk general summaries, then a final cluster-aware
    digest.
    """
    if not text.strip():
        return ""

    target_words = _compute_dynamic_target_words(num_clusters)
    max_tokens = _words_to_tokens(target_words)

    chunks = chunk_text(text)

    # -------- Single-shot (no chunking needed) --------
    if len(chunks) == 1:
        prompt = _build_prompt_cluster(text, num_clusters, target_words, language)
        return llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )

    # -------- Hierarchical (chunked) --------
    partials: List[str] = []

    for ch in chunks:
        # medium-length intermediate summaries
        p = _build_prompt_general(ch, language)
        partial = llama_client.generate_raw(
            prompt=p,
            max_tokens=350,
        )
        partials.append(partial)

    combined = " ".join(partials)

    final_prompt = _build_prompt_cluster(
        combined,
        num_clusters,
        target_words,
        language,
    )

    return llama_client.generate_raw(
        prompt=final_prompt,
        max_tokens=max_tokens,
    )

    