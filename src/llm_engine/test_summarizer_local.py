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
import sys
from pathlib import Path

# Ensure project root/src is on the import path
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))

import json
from typing import Union, List
# from langdetect import detect, DetectorFactory
from preprocessing.language_detect import detect_language
from preprocessing.translate import translate_text
from preprocessing.cleaner import clean_text
from summarizer import (
    summarize_text, 
    hierarchical_summarize, 
    hierarchical_summarize_summaries, 
    mega_summary,
    new_mega_summary,
)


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

    input_path = Path(input_dir)

    # If a file is provided, wrap it into a list and process only that file
    if input_path.is_file():
        json_files = [input_path]
    else:
        json_files = sorted(input_path.glob("*.json"))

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
    max_articles: int = 5,
    use_hierarchical: bool = True,
) -> None:
    articles = load_all_articles(input_dir)

    if not articles:
        print("Warning: No articles found Exiting.")
        return

    num_to_process = min(max_articles, len(articles))
    print(f"\n=== Running summarization demo on {num_to_process} article(s) ===\n")

    per_article_summaries: List[str] = []

    for idx, article in enumerate(articles[:num_to_process]):
        print(f"\n########## ARTICLE {idx + 1} ##########\n")

        print(">>> ORIGINAL (first 400 chars):")
        print(article[:400], "...\n")

        # clean HTML and spacing
        article = clean_text(article)
        print(">>> Cleaned article length:", len(article))

        try:
            detected_lang = detect_language(article)
        except Exception:
            detected_lang = "unknown"

        print(f">>> Detected language: {detected_lang}")

        if use_hierarchical:
            summary = hierarchical_summarize(article)
        else:
            summary = summarize_text(article)

        print("\n>>> SUMMARY:")
        print(summary)
        print("\n" + "=" * 80 + "\n")

        per_article_summaries.append(summary)

    # AFTER finishing all individual summaries
    combined_summaries = " ".join(per_article_summaries)
    print("\n========== COMBINED PER-ARTICLE SUMMARIES ==========\n")
    print(combined_summaries)
    print("\n=====================================================\n")

    # Mega summary over all per-article summaries (hierarchical to avoid token limits)
    print("\n\n########## MEGA SUMMARY OVER ALL ARTICLES ##########\n")
    mega_hierarchical = hierarchical_summarize_summaries(
        per_article_summaries,
        max_words=800,         # how big each chunk of combined summaries is (in words)
        overlap_words=120,      # overlap between chunks for context
        final_min_length=250,   # length of final mega summary (tokens)
        final_max_length=450,
    )

    mega_combined_summarized = mega_summary(   
        per_article_summaries,
        per_article_min=60,
        per_article_max=150,
        final_min=250,
        final_max=450,
    )

    mega_combined = new_mega_summary(
        per_article_summaries,
        per_article_min=60,
        per_article_max=150,
   )


    print("mega_hierarchical\n")
    print(mega_hierarchical)

    print("\n=====================================================\n")

    print("mega_combined_summarized\n")
    print(mega_combined_summarized)

    print("\n=====================================================\n")

    print("mega_combined\n")
    print(mega_combined)

    print("\n" + "#" * 80 + "\n")

    # output JSON in API format (for local testing)
    output_dir = ROOT / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    import datetime
    request_id = f"local_test_{datetime.datetime.utcnow().isoformat()}"

    output_payload = {
        "request_id": request_id,
        "summary_type": "mega_summary",
        "filters_used": {"source": "local_test"},
        "article_count": len(articles),
        "model": "bart-large-cnn",
        "language": "en",
        "final_summary": mega,
        "processed_at": datetime.datetime.utcnow().isoformat()
    }
    output_path = output_dir / f"summary_{request_id}.json"
    with open(output_path, "w") as f:
        json.dump(output_payload, f, indent=2)

    print(f">>> Saved output JSON to: {output_path}")


if __name__ == "__main__":
    # Path is relative to this file: src/llm_engine/test_summarizer_local.py
    # ../../data/input points to the data/input directory in the project root.
    input_dir = Path(__file__).resolve().parents[2] / "data" / "input" / "crawl_0_1.json" #/ "articles.json"

    # Define number of articles to summarize for this demo
    run_summarizer_demo(
        input_dir=input_dir,
        max_articles=5,
        use_hierarchical=True,
    )
