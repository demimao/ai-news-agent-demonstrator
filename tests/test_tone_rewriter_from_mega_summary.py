"""
test_tone_rewriter_from_mega_summary.py
======================================

Evaluation test for the tone rewriter using an existing mega summary.

This test:
- loads the mega summary from a previous LLaMA summarization run
- applies tone rewriting (neutral, liberal, conservative)
- prints the rewritten variants for comparison
- saves all results to a JSON file

No clustering, no FastAPI, no endpoints.
Pure tone rewriting evaluation.
"""

import json
from pathlib import Path

from llm_engine.tone_rewriter_llama import rewrite_summary


# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "output"
    / "llama_summarization_2025-12-12_20-48-48.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "output"
    / "test_tone_rewriter_from_mega_summary.json"
)


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

TONES = ["neutral", "liberal", "conservative"]
WRITING_STYLE = "journalistic"
OUTPUT_FORMAT = "paragraph"


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def load_mega_summary() -> str:
    """
    Load the mega summary text from the input JSON.
    """
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    try:
        summary = data["mega"]["summary"]
    except KeyError as exc:
        raise ValueError(
            "Could not find mega.summary in the input JSON."
        ) from exc

    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Mega summary is empty or not a string")

    return summary.strip()


# ---------------------------------------------------------------------
# Main test logic
# ---------------------------------------------------------------------

def main():
    mega_summary = load_mega_summary()

    print("\nORIGINAL MEGA SUMMARY")
    print("=" * 80)
    print(mega_summary)
    print()

    results = {
        "source_file": str(INPUT_FILE),
        "summary_type": "mega",
        "original_summary": mega_summary,
        "rewrites": {},
    }

    for tone in TONES:
        print("-" * 80)
        print(f"TONE: {tone.upper()}")
        print("-" * 80)

        rewritten = rewrite_summary(
            text=mega_summary,
            editorial_tone=tone,
            writing_style=WRITING_STYLE,
            output_format=OUTPUT_FORMAT,
        )

        print(rewritten)
        print()

        results["rewrites"][tone] = rewritten

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()