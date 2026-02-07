import sys
from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))

from llm_engine.multilingual import translate_single_article
from llm_engine.translate_en_to_de import translate_text_en_to_de


INPUT_FILE = PROJECT_ROOT / "data" / "input" / "test_articles_translation.json"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "translation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def load_articles():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------
# Test logic
# ------------------------------------------------------------------
def run_roundtrip():
    articles = load_articles()
    results = []

    for article in articles:
        # only test German articles
        if article.get("language") != "de":
            continue

        original_de = {
            "title": article.get("title", ""),
            "body": article.get("body", "")
        }

        # Phase 1: DE -> EN (normalization)
        normalized_article = translate_single_article(article)

        translated_en = {
            "title": normalized_article.get("title", ""),
            "body": normalized_article.get("body", "")
        }

        # Phase 3: EN -> DE (post-processing translation)
        back_translated_de = {
            "title": translate_en_to_de(translated_en["title"]),
            "body": translate_en_to_de(translated_en["body"])
        }

        results.append({
            "id": article.get("id"),
            "original_language": article.get("language"),
            "original_de": original_de,
            "translated_en": translated_en,
            "back_translated_de": back_translated_de
        })

    save_json(OUTPUT_DIR / "translation_roundtrip_results.json", results)


# ------------------------------------------------------------------
# Entrypoint
# ------------------------------------------------------------------
if __name__ == "__main__":
    run_roundtrip()
