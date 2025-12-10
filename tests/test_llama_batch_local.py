"""
test_llama_batch_local.py
==========================
Local helper script for testing the LLaMA batch summarization endpoint.

Usage:
    cd <project_root>/src
    python -m llm_engine.test_llama_batch_local
"""

import json
from pathlib import Path
import requests


def main():
    # Determine project root: src/... so go one level up to get /src
    project_root = Path(__file__).resolve().parents[1]

    # Paths relative to project root
    input_path = project_root.parent / "data" / "input" / "m2_articles_2.json"
    output_path = project_root.parent / "data" / "output" / "summary_m2_articles_2_llama.json"

    print(f"Loading input: {input_path}")
    print(f"Will save output to: {output_path}")

    # Load raw JSON
    with open(input_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    # Adapt to BatchRequest format if necessary
    if isinstance(raw, list):
        # Top-level is a list of articles -> wrap into BatchRequest
        payload = {
            "request_id": "m2_local_test_1",
            "filters_used": {
                "time_window": "last_24_hours",
                "category": "news"
            },
            "articles": raw,
        }
    elif isinstance(raw, dict) and "articles" in raw:
        # Already looks like a BatchRequest
        payload = raw
    else:
        print("❌ Unsupported input JSON structure. Expected list[Article] or BatchRequest with 'articles'.")
        print("Top-level keys / type:", type(raw), getattr(raw, "keys", lambda: None)())
        return

    # Send request to FastAPI
    resp = requests.post(
        "http://127.0.0.1:8000/summarize_batch",
        json=payload,
        timeout=600,
    )

    # Debug for non-200
    if resp.status_code != 200:
        print("\n❌ Error from FastAPI:")
        print("Status:", resp.status_code)
        print("Response body:\n", resp.text)
        return

    data = resp.json()

    print("\n=== Final Summary (LLaMA) ===\n")
    print(data.get("final_summary", ""))

    print("\n=== Acc to Source Summary (NEW) ===\n")
    print(data.get("summary_acc_to_source", "<missing>"))

    # Save full output JSON
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\nSaved full output to:\n{output_path}")


if __name__ == "__main__":
    main()
