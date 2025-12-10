import re
from typing import List
from api.schemas import Article

def build_acc_to_source_summary(
    articles: List[Article],
    full_summary: str,
    max_sentences: int = 2,
    top_k_sources: int = 2,
) -> str:
    """
    Build a short 'According to <source> ...' style summary as a
    rule-based post-processing step.

    Steps:
    1) Collect Article.source for all articles in the batch.
    2) Count frequency of each source; pick the top_k most frequent.
    3) Build a tagline:
         - No sources -> "According to multiple sources, "
         - 1 source   -> "According to X, "
         - 2 sources  -> "According to X and Y, "
         - >2 distinct sources but we only show top_k:
               "According to X, Y, and others, "
    4) Take the first `max_sentences` sentences from full_summary.
    5) Return: tagline + short summary body.

    If full_summary is empty, returns "".
    """
    full_summary = (full_summary or "").strip()
    if not full_summary:
        return ""

    # --- step 1 & 2: source frequency counting ---
    counts = {}
    for art in articles:
        src = (art.source or "").strip()
        if not src:
            continue
        counts[src] = counts.get(src, 0) + 1

    distinct_source_count = len(counts)

    if counts:
        sorted_sources = sorted(counts.items(), key=lambda kv: -kv[1])
        top_sources = [src for src, _ in sorted_sources[:top_k_sources]]
    else:
        top_sources = []

    # --- step 3: build tagline ---
    if not top_sources:
        tagline = "According to multiple sources, "
    elif len(top_sources) == 1:
        tagline = f"According to {top_sources[0]}, "
    else:
        # len(top_sources) >= 2
        if distinct_source_count <= top_k_sources:
            # exactly the sources we show
            tagline = f"According to {top_sources[0]} and {top_sources[1]}, "
        else:
            # there are more sources than we display
            tagline = f"According to {top_sources[0]}, {top_sources[1]}, and others, "

    # --- step 4: extract first N sentences from the full summary ---
    sentences = re.split(r'(?<=[.!?])\s+', full_summary)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return ""

    short_body = " ".join(sentences[:max_sentences]).strip()
    if not short_body:
        return ""

    # --- step 5: combine ---
    return f"{tagline}{short_body}"