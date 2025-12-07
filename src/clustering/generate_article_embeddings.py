import json
import os
from typing import List, Dict
from clustering.embeddings import encode

"""
This script loads all article JSON files, extracts the 'body' field (or 'text' if present),
applies chunking (if needed), generates embeddings using the encode() function,
and stores the results in a clean list-based output format.

IMPORTANT:
The output is now ALWAYS a list, not a dictionary.
This ensures compatibility with all downstream modules:
HDBSCAN, representative extraction, labeling, summarization.
"""

# -------- SETTINGS --------
ARTICLE_FILES = [
    "src/m2_articles_1.json",
    "src/m2_articles_2.json"
]

OUTPUT_EMBEDDINGS = "data/article_embeddings.json"
CHUNK_SIZE = 400       # characters per chunk
OVERLAP = 50           # overlapping characters for smoother transitions


def load_articles() -> List[Dict]:
    """Load all JSON article files and merge into a list."""
    articles = []
    for path in ARTICLE_FILES:
        if not os.path.exists(path):
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, "r", encoding="utf8") as f:
            data = json.load(f)
            articles.extend(data)

    return articles


def chunk_text(text: str, size: int, overlap: int) -> List[str]:
    """
    Split long text into overlapping chunks.

    Example:
       size = 400, overlap = 50:
       chunk1: text[0:400]
       chunk2: text[350:750]
    """
    if len(text) <= size:
        return [text]

    chunks = []
    step = size - overlap

    for start in range(0, len(text), step):
        end = start + size
        chunks.append(text[start:end])
        if end >= len(text):
            break

    return chunks


def encode_article(text: str) -> List[float]:
    """Encode an article: chunk text, encode chunks, apply mean pooling."""
    chunks = chunk_text(text, CHUNK_SIZE, OVERLAP)
    embeddings = encode(chunks)

    # Mean pooling across chunk embeddings
    return embeddings.mean(axis=0).tolist()


def main():
    print("Loading articles...")
    articles = load_articles()
    print(f"Loaded {len(articles)} articles")

    results = []

    for idx, article in enumerate(articles):

        # Extract text consistently
        text = article.get("body") or article.get("text") or ""

        if not text.strip():
            print(f"Skipping empty article at index {idx}")
            continue

        embedding = encode_article(text)

        results.append({
            "id": article.get("id", idx),
            "title": article.get("title", ""),
            "embedding": embedding
        })

        # Progress print
        if idx % 10 == 0:
            print(f"Processed {idx + 1}/{len(articles)} articles")

    print("Saving embeddings...")
    os.makedirs("data", exist_ok=True)

    # Save list-based JSON
    with open(OUTPUT_EMBEDDINGS, "w", encoding="utf8") as f:
        json.dump(results, f, indent=2)

    print(f"Done! Saved embeddings to: {OUTPUT_EMBEDDINGS}")


if __name__ == "__main__":
    main()
