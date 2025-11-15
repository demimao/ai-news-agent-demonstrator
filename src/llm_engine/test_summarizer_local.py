"""
test_summarizer_local.py
========================

This module provides a local testing script for the BART-based summarization
component. It loads an external JSON dataset (e.g., crawl_0_0.json), extracts
article text, and evaluates the summarizer on single or multiple articles.
This file is used for development and debugging, independent of the API or
full pipeline, enabling quick verification of summarizer behavior.
"""

import json
from pathlib import Path

# Import your summarization function
from summarizer import summarize_text


def load_dataset(path: str):
    """Load the JSON dataset and return as a dict."""
    json_path = Path(path)
    with json_path.open("r") as f:
        return json.load(f)


def test_single_article(data):
    """Summarize the first article in the dataset."""
    first_key = list(data.keys())[0]
    article = data[first_key]["maintext"]

    print("\n=== ORIGINAL TEXT ===")
    print(article, "...\n")

    summary = summarize_text(article)

    print("=== SUMMARY ===")
    print(summary)
    print("\n" + "=" * 60 + "\n")


def test_multiple_articles(data, n=3):
    """Summarize the first n articles."""
    keys = list(data.keys())[:n]
    articles = [data[k]["maintext"] for k in keys]

    print(f"\n=== Summarizing {n} articles ===\n")

    summaries = summarize_text(articles)

    for i, summary in enumerate(summaries):
        print(f"\n--- Article {i+1} Summary ---")
        print(summary)
        print("\n")


if __name__ == "__main__":
    # Adjust this path if needed
    dataset_path = "../../data/input/crawl_0_0.json"

    print("Loading dataset...")
    data = load_dataset(dataset_path)

    print("Dataset loaded. Number of articles:", len(data))

    # Test 1 article
    test_single_article(data)

    # Test first 3 articles
    # test_multiple_articles(data, n=3)
