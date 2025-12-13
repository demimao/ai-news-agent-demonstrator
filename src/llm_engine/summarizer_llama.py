from __future__ import annotations

from typing import List, Optional

from . import llama_client


# ---------------------------------------------------------------------------
# Length / token utilities
# ---------------------------------------------------------------------------

def _get_length_config():
    cfg = llama_client.get_length_control_config()
    # configurable
    per_cluster_words = int(cfg.get("per_cluster_words", 150))
    max_words = int(cfg.get("max_words", 1200))
    tokens_per_word = float(cfg.get("tokens_per_word", 1.3))
    return per_cluster_words, max_words, tokens_per_word


def _words_to_tokens(words: int, margin: float = 1.3) -> int:
    _, _, tokens_per_word = _get_length_config()
    return int(words * tokens_per_word * margin)


def _approx_tokens(text: str) -> int:
    _, _, tokens_per_word = _get_length_config()
    word_count = len(text.split())
    return int(word_count * tokens_per_word)


def _needs_hierarchical(text: str) -> bool:
    if not text.strip():
        return False
    approx_tok = _approx_tokens(text)
    ctx = llama_client.get_context_tokens()  # e.g. 128_000
    return approx_tok > ctx


def _soft_truncate_words(text: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])


# ---------------------------------------------------------------------------
# Chunking logic for hierarchical safeguard
# ---------------------------------------------------------------------------

def _chunk_text(
    text: str,
    max_words: Optional[int] = None,
    overlap_words: int = 200,
) -> List[str]:
    words = text.split()
    n = len(words)
    if n == 0:
        return [""]

    if max_words is None:
        ctx_tokens = llama_client.get_context_tokens()
        _, _, tokens_per_word = _get_length_config()
        approx_words = int(ctx_tokens * 0.8 / tokens_per_word)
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
# Prompt builders
# ---------------------------------------------------------------------------

def _build_prompt_cluster_single(
    text: str,
    target_words: int,
    language: str = "en",
) -> str:
    return (
        "You are a news summarization assistant.\n"
        "All articles describe the same news topic.\n"
        f"Write a single coherent summary in {language} of about {target_words} words.\n"
        "Focus on the main facts, actors, locations, and timeline.\n"
        "Avoid repetition and do not invent information that is not in the text.\n"
        "Write in continuous prose, no bullet points or markdown.\n\n"
        f"TEXT:\n{text}\n\nSUMMARY:"
    )


def _build_prompt_category(
    text: str,
    num_clusters: int,
    target_words: int,
    language: str = "en",
) -> str:
    return (
        "You are writing a news category digest.\n"
        f"The input consists of summaries of {num_clusters} news clusters in the same category.\n"
        f"Write a single coherent digest in {language} of about {target_words} words.\n"
        "Cover all clusters proportionally and avoid redundancy.\n"
        "Highlight key actors, events, and how the stories relate.\n"
        "Do not invent information that is not in the text.\n"
        "Write in continuous prose, no bullet points or markdown.\n\n"
        f"TEXT:\n{text}\n\nSUMMARY:"
    )


def _build_prompt_mega(
    text: str,
    num_clusters: int,
    target_words: int,
    language: str = "en",
) -> str:
    return (
        "You are writing a global news briefing.\n"
        f"The input consists of summaries of {num_clusters} news clusters from multiple categories.\n"
        f"Write a single coherent high-level summary in {language} of about {target_words} words.\n"
        "Prioritize the most important and globally relevant stories while still covering all clusters.\n"
        "Maintain a neutral journalistic tone and avoid redundancy.\n"
        "Do not invent information that is not in the text.\n"
        "Write in continuous prose, no bullet points or markdown.\n\n"
        f"TEXT:\n{text}\n\nSUMMARY:"
    )


# ---------------------------------------------------------------------------
# Hierarchical helpers (rarely used safeguard when > context)
# ---------------------------------------------------------------------------

def _hierarchical_summarize(
    text: str,
    build_prompt,
    target_words: int,
    language: str,
) -> str:
    """Generic hierarchical safeguard, used when input ≈ beyond 128K tokens."""
    max_tokens = _words_to_tokens(target_words)
    chunks = _chunk_text(text)

    partials: List[str] = []
    
    intermediate_words = max(int(target_words / max(1, len(chunks))), 80)

    for ch in chunks:
        prompt = build_prompt(ch, intermediate_words, language)
        partial = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=_words_to_tokens(intermediate_words),
        )
        partials.append(partial)

    combined = " ".join(partials)
    final_prompt = build_prompt(combined, target_words, language)
    final = llama_client.generate_raw(
        prompt=final_prompt,
        max_tokens=max_tokens,
    )
    return final


# ---------------------------------------------------------------------------
# 1) Cluster-level summary (per topic)
# ---------------------------------------------------------------------------

def summarize_cluster_with_llama(
    text: str,
    num_clusters: Optional[int] = None,  # num_clusters intentionally unused here; cluster summaries are fixed-length
    language: str = "en",
) -> str:
    if not text.strip():
        return ""

    per_cluster_words, _, _ = _get_length_config()
    target_words = per_cluster_words  # e.g. 150
    max_tokens = _words_to_tokens(target_words)

    if _needs_hierarchical(text):
        summary = _hierarchical_summarize(
            text=text,
            build_prompt=_build_prompt_cluster_single,
            target_words=target_words,
            language=language,
        )
    else:
        prompt = _build_prompt_cluster_single(text, target_words, language)
        summary = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )

    return summary


# ---------------------------------------------------------------------------
# 2) Category-level summary (within one news category)
# ---------------------------------------------------------------------------

def summarize_category_with_llama(
    text: str,
    num_clusters: int,
    language: str = "en",
) -> str:
    """
    text: concatenation of all cluster summaries in this category
    num_clusters: number of clusters in this category
    """
    if not text.strip():
        return ""

    per_cluster_words, max_words, _ = _get_length_config()
    target_words = min(per_cluster_words * max(num_clusters, 1), max_words)  # e.g. ≤ 1200
    max_tokens = _words_to_tokens(target_words)

    if _needs_hierarchical(text):
        summary = _hierarchical_summarize(
            text=text,
            build_prompt=lambda t, w, lang: _build_prompt_category(t, num_clusters, w, lang),
            target_words=target_words,
            language=language,
        )
    else:
        prompt = _build_prompt_category(text, num_clusters, target_words, language)
        summary = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )

    # soft truncate to target words to enforce UI word limits without re-running LLaMA
    return _soft_truncate_words(summary, target_words)


# ---------------------------------------------------------------------------
# 3) MEGA summary (across all categories)
# ---------------------------------------------------------------------------

def summarize_mega_with_llama(
    text: str,
    total_clusters: int,
    language: str = "en",
) -> str:
    """
    text: concatenation of all cluster summaries across all categories
    total_clusters: total number of clusters in the whole briefing
    """
    if not text.strip():
        return ""

    per_cluster_words, max_words, _ = _get_length_config()
    target_words = min(per_cluster_words * max(total_clusters, 1), max_words)
    max_tokens = _words_to_tokens(target_words)

    if _needs_hierarchical(text):
        summary = _hierarchical_summarize(
            text=text,
            build_prompt=lambda t, w, lang: _build_prompt_mega(t, total_clusters, w, lang),
            target_words=target_words,
            language=language,
        )
    else:
        prompt = _build_prompt_mega(text, total_clusters, target_words, language)
        summary = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=max_tokens,
        )

    # soft truncate to target words
    return _soft_truncate_words(summary, target_words)
