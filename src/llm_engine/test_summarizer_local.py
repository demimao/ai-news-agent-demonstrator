"""
test_summarizer_local.py
========================

This module provides a local testing script for the BART-based summarization
component. It loads all JSON datasets inside `data/input/`, extracts article
text, and runs the summarizer on a subset of articles.

The goal is to mimic a normal pipeline step:
    JSON → articles → summarization → printed output

This script is for development and debugging only and is not part of the API
or production pipeline.
"""

import json
from pathlib import Path
from typing import Union, List

from summarizer import summarize_text, hierarchical_summarize, summarize_summaries


def load_all_articles(input_dir: Union[str, Path]) -> List[str]:
    """
    Load ALL articles from ALL JSON files inside data/input.

    Supports different JSON shapes:
    - Dict[str, Dict]: {"0": {"maintext": "...", ...}, ...}
    - Dict[str, str]:  {"0": "some text ...", ...}
    - List[Dict] or List[str]

    Skips:
    - Empty files
    - Invalid JSON files
    - Records without usable text

    Returns
    -------
    List[str]
        A list containing article texts for all articles found.
    """
    input_dir = Path(input_dir)
    json_files = sorted(input_dir.glob("*.json"))

    if not json_files:
        raise FileNotFoundError(f"No JSON files found in {input_dir}")

    articles: List[str] = []

    for jf in json_files:
        print(f"Loading file: {jf.name}")

        # Read raw content
        try:
            with jf.open("r") as f:
                raw = f.read().strip()
        except OSError as e:
            print(f"Warning: Could not read file {jf.name}: {e}")
            continue

        # Skip empty files
        if not raw:
            print(f"Warning: Skipping empty file {jf.name}")
            continue

        # Parse JSON
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            print(f"Warning: Skipping invalid JSON file {jf.name}: {e}")
            continue

        # Normalize to iterable (key, record)
        if isinstance(data, dict):
            items = data.items()
        elif isinstance(data, list):
            items = enumerate(data)
        else:
            print(f"Warning: Unsupported JSON top-level type in {jf.name}: {type(data)}")
            continue

        # Extract text from records
        for key, record in items:
            text = ""

            # Case A: record is a dict → check common text fields
            if isinstance(record, dict):
                for field in ("maintext", "text", "content", "article", "body"):
                    value = record.get(field)
                    if isinstance(value, str) and value.strip():
                        text = value
                        break

            # Case B: record is a string → treat as article text
            elif isinstance(record, str):
                text = record

            # Ignore other types
            else:
                continue

            text = text.strip()
            if text:
                articles.append(text)

    print(f"Total articles loaded: {len(articles)}")
    return articles


def run_summarizer_demo(
    input_dir: Union[str, Path],
    max_articles: int = 3,
    use_hierarchical: bool = True,
) -> None:
    """
    Load articles from data/input and run the summarizer on a subset.

    Parameters
    ----------
    input_dir : str | Path
        Directory containing JSON input files.
    max_articles : int
        Number of articles to summarize for this demo.
    use_hierarchical : bool
        If True, use hierarchical_summarize() for each article.
        If False, use summarize_text() directly.
    """
    articles = load_all_articles(input_dir)

    if not articles:
        print("Warning: No articles found Exiting.")
        return

    num_to_process = min(max_articles, len(articles))
    print(f"\n=== Running summarization demo on {num_to_process} article(s) ===\n")

    # NEW: collect per-article summaries
    article_summaries: List[str] = []

    for idx, article in enumerate(articles[:num_to_process]):
        print(f"\n########## ARTICLE {idx + 1} ##########\n")

        print(">>> ORIGINAL (first 400 chars):")
        print(article[:400], "...\n")

        if use_hierarchical:
            print(">>> Using hierarchical_summarize()")
            summary = hierarchical_summarize(article)
        else:
            print(">>> Using summarize_text()")
            summary = summarize_text(article)

        print("\n>>> SUMMARY:")
        print(summary)
        print("\n" + "=" * 80 + "\n")

        # NEW: store the summary for mega-summary later
        article_summaries.append(summary)

    # NEW: after processing all articles, create one mega-summary
    print("\n\n########## MEGA SUMMARY OVER ALL ARTICLES ##########\n")
    mega_summary = summarize_summaries(
        article_summaries,
        min_length=50,   # you can tweak these
        max_length=200,  # depends on how long you want the global summary
    )
    print(mega_summary)
    print(f"The length of the mega-summary is {len(mega_summary.split())} words.")
    print("\n" + "#" * 80 + "\n")



if __name__ == "__main__":
    # Path is relative to this file: src/llm_engine/test_summarizer_local.py
    # ../../data/input points to the data/input directory in the project root.
    input_dir = Path(__file__).resolve().parents[2] / "data" / "input"

    # Define number of articles to summarize for this demo
    run_summarizer_demo(
        input_dir=input_dir,
        max_articles=8,
        use_hierarchical=True,
    )
