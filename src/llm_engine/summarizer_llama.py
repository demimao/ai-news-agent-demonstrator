"""
summarizer_llama.py
====================
LLaMA-3 based summarization module for the LLM Processing Pipeline.

Purpose
-------
This module implements news summarization using the LLaMA 3 model via Ollama.
It sits on top of `llama_client.py` and provides higher-level summarization
primitives that match the project's design:

- Single-document summarization with configurable summary_length:
    * short  = 50-100 words   (approx.)
    * medium = 150-250 words  (approx.)
    * long   = 300-600 words  (approx.)
- Hierarchical summarization for long texts:
    * Chunk the input text when it exceeds the LLaMA context window
    * Summarize each chunk individually
    * Summarize the concatenated partial summaries again (mega-summary)
- Automatic adaptation to the LLaMA token window:
    * If the text is small enough, run a single-shot summary
    * If too large, fall back to hierarchical summarization

Benefits
--------
- Keeps all LLaMA-specific summarization logic in one place
- Respects deterministic generation settings defined in `llama3.yaml`
- Provides a clear interface for the API layer and clustering layer
- Makes it easy to plug LLaMA into the existing BART-based pipeline
"""

from __future__ import annotations

from typing import Literal, List, Dict

from . import llama_client


# ---------------------------------------------------------------------------
# Types and static configuration
# ---------------------------------------------------------------------------

# Allowed labels for summary length presets
SummaryLength = Literal["short", "medium", "long"]


def _estimate_tokens(text: str) -> int:
    """
    Rough token estimation function.

    We assume:
        1 token ≈ 0.75 English words

    We use this to decide whether we are close to the context limit
    and if we should chunk the text for hierarchical summarization.
    """
    words = len(text.split())
    return int(words / 0.75)


# ---------------------------------------------------------------------------
# Prompt construction helpers
# ---------------------------------------------------------------------------

def _build_prompt_for_chunk(
    text: str,
    summary_length: SummaryLength,
    language: str = "en",
) -> str:
    """
    Build a LLaMA prompt for summarizing a single chunk of news content.

    Parameters
    ----------
    text : str
        The raw text of a single article or chunked segment.
    summary_length : SummaryLength
        One of {"short", "medium", "long"}.
        Used only to describe the approximate length in the instruction.
    language : str
        Output language (e.g. "en" or "de").

    Returns
    -------
    str
        Full prompt to be sent to LLaMA.
    """
    preset = llama_client.get_summary_length_preset(summary_length)
    target_words = preset["target_words"]

    header = (
        "You are a news summarization assistant.\n"
        f"Summarize the following news content in {language} "
        f"in about {target_words} words.\n"
        "Focus on key facts, actors, numbers, locations, and time points.\n"
        "Do NOT invent facts that are not supported by the text.\n"
        "Keep the style neutral and journalistic.\n"
    )

    return f"{header}\nTEXT:\n{text}\n\nSUMMARY:"


def _build_prompt_for_mega_summary(
    text: str,
    summary_length: SummaryLength,
    language: str = "en",
) -> str:
    """
    Build a LLaMA prompt for summarizing multiple partial summaries
    into a single coherent mega-summary.

    Parameters
    ----------
    text : str
        Concatenation of partial summaries (one per chunk or per article).
    summary_length : SummaryLength
        Desired final length bucket ("short", "medium", "long").
    language : str
        Output language (e.g. "en" or "de").

    Returns
    -------
    str
        Full prompt to be sent to LLaMA.
    """
    preset = llama_client.get_summary_length_preset(summary_length)
    target_words = preset["target_words"]

    header = (
        "You are summarizing multiple partial news summaries.\n"
        f"Write a single coherent global summary in {language} "
        f"with about {target_words} words.\n"
        "Avoid redundancy and repetition.\n"
        "Preserve all major topics, actors, and events from the input.\n"
        "Do NOT add any information that is not mentioned in the input.\n"
        "Keep the narrative clear and logically structured.\n"
    )

    return f"{header}\nPARTIAL_SUMMARIES:\n{text}\n\nGLOBAL_SUMMARY:"


# ---------------------------------------------------------------------------
# Chunking logic
# ---------------------------------------------------------------------------

def chunk_text(
    text: str,
    max_words: int = 1600,
    overlap_words: int = 200,
) -> List[str]:
    """
    Split a long text into overlapping word-based chunks.

    Parameters
    ----------
    text : str
        Full text of one or multiple articles.
    max_words : int
        Maximum words per chunk (before overlap).
        This should be chosen so that each chunk fits comfortably into
        the available context window after tokenization.
    overlap_words : int
        Number of words to overlap between consecutive chunks to
        preserve context continuity.

    Returns
    -------
    List[str]
        List of chunk strings.
    """
    words = text.split()
    n = len(words)
    if n <= max_words:
        # Text is short enough; no need to split
        return [" ".join(words)]

    chunks: List[str] = []
    start = 0

    while start < n:
        end = min(start + max_words, n)
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))

        if end == n:
            break

        # Move the start index forward, but keep some overlap
        start = end - overlap_words

    return chunks


# ---------------------------------------------------------------------------
# Public summarization API
# ---------------------------------------------------------------------------

def summarize_with_llama(
    text: str,
    summary_length: SummaryLength = "medium",
    language: str = "en",
) -> str:
    """
    Summarize a single (possibly long) text using LLaMA 3.

    This function automatically:
    - Estimates the token length of the input
    - Compares it to the model's context window
    - Uses either single-shot summarization or hierarchical summarization

    Parameters
    ----------
    text : str
        Raw input text, already cleaned and (optionally) translated to English.
    summary_length : SummaryLength, default "medium"
        One of {"short", "medium", "long"}.
        Controls the approximate output length via configuration presets.
    language : str, default "en"
        Output language for the summary.

    Returns
    -------
    str
        Final summary generated by LLaMA.
    """
    if not text.strip():
        return ""

    approx_tokens = _estimate_tokens(text)
    context_tokens = llama_client.get_context_tokens()

    # Safety margin: we only trust ~80% of the declared context window
    hard_limit = int(context_tokens * 0.8)

    if approx_tokens <= hard_limit:
        # Single-shot summarization is safe within the context window
        prompt = _build_prompt_for_chunk(
            text=text,
            summary_length=summary_length,
            language=language,
        )
        # Let llama_client decide max_tokens based on summary_length preset
        return llama_client.generate_raw(
            prompt=prompt,
            summary_length=summary_length,
        )

    # Too long for a single LLaMA call → use hierarchical summarization
    return hierarchical_summarize_llama(
        text=text,
        summary_length=summary_length,
        language=language,
    )


def hierarchical_summarize_llama(
    text: str,
    summary_length: SummaryLength = "medium",
    language: str = "en",
    chunk_max_words: int = 1600,
    overlap_words: int = 200,
) -> str:
    """
    Perform hierarchical summarization using LLaMA 3.

    Steps:
    1. Split the input text into overlapping word-based chunks.
    2. Summarize each chunk individually to a medium-length partial summary.
    3. Concatenate all partial summaries.
    4. Summarize the concatenation again to obtain the final mega-summary,
       honoring the requested summary_length (short/medium/long).

    Parameters
    ----------
    text : str
        Raw input text to summarize.
    summary_length : SummaryLength, default "medium"
        Desired length of the final mega-summary.
    language : str, default "en"
        Output language for the summaries.
    chunk_max_words : int, default 1600
        Maximum number of words per chunk before overlap.
    overlap_words : int, default 200
        Number of overlapping words between successive chunks.

    Returns
    -------
    str
        Final mega-summary generated by LLaMA.
    """
    if not text.strip():
        return ""

    # 1. Chunk the input text
    chunks = chunk_text(
        text=text,
        max_words=chunk_max_words,
        overlap_words=overlap_words,
    )

    # 2. Summarize each chunk to a medium-sized partial summary
    partial_summaries: List[str] = []
    for ch in chunks:
        chunk_prompt = _build_prompt_for_chunk(
            text=ch,
            summary_length="medium",  # fixed medium for stability
            language=language,
        )
        partial = llama_client.generate_raw(
            prompt=chunk_prompt,
            summary_length="medium",
        )
        partial_summaries.append(partial)

    # Edge case: only a single chunk → return its summary directly
    if len(partial_summaries) == 1:
        return partial_summaries[0]

    # 3. Concatenate the partial summaries
    combined_partials = " ".join(partial_summaries)

    # 4. Run a final mega-summary pass respecting the requested summary_length
    mega_prompt = _build_prompt_for_mega_summary(
        text=combined_partials,
        summary_length=summary_length,
        language=language,
    )
    final_summary = llama_client.generate_raw(
        prompt=mega_prompt,
        summary_length=summary_length,
    )

    return final_summary


def mega_summary_from_article_summaries(
    article_summaries: List[str],
    summary_length: SummaryLength = "long",
    language: str = "en",
) -> str:
    """
    Build a mega-summary from a list of pre-computed per-article summaries.

    This is useful when:
    - Each article has already been summarized individually
    - We want to aggregate them into one global summary (e.g. cluster summary)

    Parameters
    ----------
    article_summaries : List[str]
        List of short or medium-length summaries (one per article or chunk).
    summary_length : SummaryLength, default "long"
        Desired final length bucket for the mega-summary.
    language : str, default "en"
        Output language.

    Returns
    -------
    str
        Final aggregated mega-summary generated by LLaMA.
    """
    if not article_summaries:
        return ""

    # Combine all individual summaries into one long text
    combined = " ".join(article_summaries)

    # Use the same mega-summary prompt builder as hierarchical_summarize_llama
    mega_prompt = _build_prompt_for_mega_summary(
        text=combined,
        summary_length=summary_length,
        language=language,
    )
    final_summary = llama_client.generate_raw(
        prompt=mega_prompt,
        summary_length=summary_length,
    )

    return final_summary
