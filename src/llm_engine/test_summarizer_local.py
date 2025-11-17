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
from pathlib import Path
from typing import Union, List
#from langdetect import detect, DetectorFactory
from preprocessing.language_detect import detect_language
from preprocessing.translate import translate_text
from preprocessing.cleaner import clean_text
from summarizer import summarize_text, hierarchical_summarize, hierarchical_summarize_summaries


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
    max_articles: int = 3,
    use_hierarchical: bool = True,
) -> None:
    articles = load_all_articles(input_dir)

    if not articles:
        print("Warning: No articles found Exiting.")
        return

    num_to_process = min(max_articles, len(articles))
    print(f"\n=== Running summarization demo on {num_to_process} article(s) ===\n")

    article_summaries: List[str] = []

    for idx, article in enumerate(articles[:num_to_process]):
        print(f"\n########## ARTICLE {idx + 1} ##########\n")

        print(">>> ORIGINAL (first 400 chars):")
        print(article[:400], "...\n")

        # clean HTML and spacing
        article = clean_text(article)
        print(">>> Cleaned article length:", len(article))

        # Simple heuristic detection (langdetect unreliable)
        # def heuristic_detect(text):
        #     german_keywords = [" der ", " die ", " das ", " nicht ", " ist ", " aber ", " mit "]
        #     score = sum(1 for kw in german_keywords if kw in text.lower())
        #     return "de" if score >= 2 else "en"

        # detected_lang = heuristic_detect(article)
        # print(">>> Heuristic language detection:", detected_lang)

        # # Translate if German
        # if detected_lang == "de":
        #     print(">>> Translating (DE → EN)...")
        #     article = translate_text(article, target_language="en")
        # else:
        #     print(">>> No translation needed.")

        # detect language
        try:
            detected_lang = detect_language(article)
        except Exception:
            detected_lang = "unknown"

        # print(f">>> Detected language: {detected_lang}")

        # translate if not English
        if detected_lang != "en":
            print(">>> Translating to English...")
            article = translate_text(article, target_language="en")
        else:
            print(">>> No translation needed.")

        if use_hierarchical:
            print(">>> Using hierarchical_summarize()")
            summary = hierarchical_summarize(article)
        else:
            print(">>> Using summarize_text()")
            summary = summarize_text(article)

        print("\n>>> SUMMARY:")
        print(summary)
        print("\n" + "=" * 80 + "\n")

        article_summaries.append(summary)

    # Mega summary over all per-article summaries (hierarchical to avoid token limits)
    print("\n\n########## MEGA SUMMARY OVER ALL ARTICLES ##########\n")
    mega_summary = hierarchical_summarize_summaries(
        article_summaries,
        max_words=300,         # how big each chunk of combined summaries is (in words)
        overlap_words=50,      # overlap between chunks for context
        final_min_length=80,   # length of final mega summary (tokens)
        final_max_length=250,
    )
    print(mega_summary)
    print("\n" + "#" * 80 + "\n")




if __name__ == "__main__":
    # Path is relative to this file: src/llm_engine/test_summarizer_local.py
    # ../../data/input points to the data/input directory in the project root.
    input_dir = Path(__file__).resolve().parents[2] / "data" / "input" / "articles.json"

    # Define number of articles to summarize for this demo
    run_summarizer_demo(
        input_dir=input_dir,
        max_articles=2,
        use_hierarchical=True,
    )
