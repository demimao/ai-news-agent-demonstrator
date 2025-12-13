from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime

from llm_engine.multilingual import translate_batch_articles


def load_articles(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_output(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def print_summary(original, translated):
    print("-" * 80)
    print(f"ID: {original.get('id')}")
    print(f"Original lang: {original.get('language')}")
    print(f"Original title (first 60 chars): {original.get('title')[:60]}")
    print()
    print(f"Translated title (first 60 chars): {translated.get('title')[:60]}")
    print(f"Translated body length: {len(translated.get('body', ''))} chars")
    print("-" * 80)


def main():
    BASE_DIR = Path(__file__).resolve().parents[1]   # project root
    input_path = BASE_DIR / "data" / "input" / "german_articles.json"
    output_path = BASE_DIR / "data" / "output" / f"translated_articles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    print(f"Loading articles from: {input_path}")
    articles = load_articles(input_path)
    print(f"Loaded {len(articles)} articles.")

    print("\nTranslating articles...\n")
    translated_articles = translate_batch_articles(articles)

    # Print a few samples to terminal
    for orig, tr in zip(articles[:3], translated_articles[:3]):
        print_summary(orig, tr)

    save_output(output_path, translated_articles)
    print(f"\nSaved translated articles to:\n  {output_path}\n")


if __name__ == "__main__":
    main()
