"""
test_tone_rewriter_from_mega_summary.py
======================================

Evaluation test for the tone rewriter using an existing mega summary.

This test:
- loads the mega summary from a previous LLaMA summarization run
- applies rewriting with different combinations of
  editorial tone, writing style, and output format
- prints the rewritten variants for comparison
- saves all results to a JSON file

Pure post-processing evaluation.
No clustering, no FastAPI, no endpoints.
"""

import json
from pathlib import Path

from src.llm_engine.tone_rewriter_llama import rewrite_summary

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
# Test configurations
# ---------------------------------------------------------------------

TEST_VARIANTS = [
    {
        "name": "neutral_journalistic_paragraph",
        "editorial_tone": "neutral",
        "writing_style": "journalistic",
        "output_format": "paragraph",
    },
    {
        "name": "liberal_linkedin_bullet_points",
        "editorial_tone": "liberal",
        "writing_style": "linkedin",
        "output_format": "bullet_points",
    },
    {
        "name": "conservative_executive_tldr",
        "editorial_tone": "conservative",
        "writing_style": "executive",
        "output_format": "tldr",
    },
]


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
        "variants": {},
    }

    for variant in TEST_VARIANTS:
        name = variant["name"]

        print("=" * 80)
        print(f"VARIANT: {name}")
        print("=" * 80)
        print(
            f"tone={variant['editorial_tone']}, "
            f"style={variant['writing_style']}, "
            f"format={variant['output_format']}"
        )
        print("-" * 80)

        rewritten = rewrite_summary(
            text=mega_summary,
            editorial_tone=variant["editorial_tone"],
            writing_style=variant["writing_style"],
            output_format=variant["output_format"],
        )

        print(rewritten)
        print()

        results["variants"][name] = {
            "editorial_tone": variant["editorial_tone"],
            "writing_style": variant["writing_style"],
            "output_format": variant["output_format"],
            "rewritten_text": rewritten,
        }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
