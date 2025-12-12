# tests/test_local_llama.py
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from llm_engine.summarizer_llama import (
    summarize_cluster_with_llama,
    summarize_category_with_llama,
    summarize_mega_with_llama,
)

# =============================================================================
# Paths
# =============================================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
OUTPUT_FILE = OUTPUT_DIR / f"llama_summarization_{RUN_ID}.json"

# =============================================================================
# Helpers
# =============================================================================

def wc(text: str) -> int:
    return len(text.split())


def join_articles(articles: List[str]) -> str:
    return "\n\n---\n\n".join(
        f"ARTICLE {i+1}:\n{a.strip()}" for i, a in enumerate(articles)
    )


def build_test_corpus() -> Dict[str, Dict[str, List[str]]]:
    return {
        "World / Diplomacy": {
            "EU migration talks": [
                "European leaders met in Brussels to discuss measures to curb irregular migration.",
                "A draft proposal highlighted divisions among member states over asylum rules.",
                "Diplomats said talks remain difficult but further negotiations are planned.",
            ],
            "Ceasefire negotiations": [
                "Mediators resumed talks aimed at extending a fragile ceasefire.",
                "Aid agencies called for guarantees on humanitarian access.",
                "Disagreements persist over sequencing of political and security steps.",
            ],
            "Sanctions enforcement": [
                "Several countries announced new sanctions targeting shipping networks.",
                "Regulators said enforcement would focus on financial intermediaries.",
                "Analysts warned of rising compliance costs for exporters.",
            ],
        },
        "Business / Markets": {
            "Oil price volatility": [
                "Oil prices rose after reports of supply disruptions.",
                "A pipeline maintenance announcement raised concerns about flows.",
                "Investors watched demand indicators and geopolitical risk.",
            ],
            "Central bank signals": [
                "Policymakers signaled interest rates may stay restrictive.",
                "Markets repriced expectations for future cuts.",
                "Officials emphasized data dependence.",
            ],
            "Tech earnings": [
                "A major tech firm reported stronger revenue.",
                "The company announced targeted layoffs.",
                "Investors focused on margins and AI spending.",
            ],
        },
        "Science / Health / Tech": {
            "Respiratory season": [
                "Hospitals reported rising respiratory admissions.",
                "Health officials urged vaccination for high-risk groups.",
                "Clinics extended opening hours to reduce pressure.",
            ],
            "Platform regulation": [
                "A draft law would require platforms to share data with researchers.",
                "Companies warned about trade secret exposure.",
                "Civil society groups called for stronger privacy safeguards.",
            ],
            "Space launch delay": [
                "A space agency delayed a launch after inspections.",
                "Officials said the delay is precautionary.",
                "A revised timeline is expected soon.",
            ],
        },
    }

# =============================================================================
# Main test
# =============================================================================

def main() -> None:
    corpus = build_test_corpus()

    output: Dict[str, any] = {
        "run_id": RUN_ID,
        "stats": {
            "num_categories": len(corpus),
            "num_clusters": 0,
        },
        "clusters": {},
        "categories": {},
        "mega": {},
    }

    # ------------------------------------------------------------
    # Cluster summaries
    # ------------------------------------------------------------
    category_cluster_summaries: Dict[str, List[Tuple[str, str]]] = {}

    for category, clusters in corpus.items():
        output["clusters"][category] = {}
        category_cluster_summaries[category] = []

        for cluster_name, articles in clusters.items():
            text = join_articles(articles)
            summary = summarize_cluster_with_llama(text, language="en")

            output["clusters"][category][cluster_name] = {
                "words": wc(summary),
                "summary": summary,
            }

            category_cluster_summaries[category].append((cluster_name, summary))
            output["stats"]["num_clusters"] += 1

            print(f"[CLUSTER] {category} | {cluster_name} | words={wc(summary)}")

    # ------------------------------------------------------------
    # Category summaries
    # ------------------------------------------------------------
    for category, cluster_summaries in category_cluster_summaries.items():
        num_clusters = len(cluster_summaries)

        category_input = "\n\n".join(
            f"CLUSTER: {name}\n{summary}"
            for name, summary in cluster_summaries
        )

        category_summary = summarize_category_with_llama(
            category_input,
            num_clusters=num_clusters,
            language="en",
        )

        output["categories"][category] = {
            "clusters": num_clusters,
            "words": wc(category_summary),
            "summary": category_summary,
        }

        print(f"[CATEGORY] {category} | clusters={num_clusters} | words={wc(category_summary)}")

    # ------------------------------------------------------------
    # Mega summary
    # ------------------------------------------------------------
    mega_input = "\n\n".join(
        f"CATEGORY: {cat}\n{data['summary']}"
        for cat, data in output["categories"].items()
    )

    mega_summary = summarize_mega_with_llama(
        mega_input,
        total_clusters=output["stats"]["num_clusters"],
        language="en",
    )

    output["mega"] = {
        "total_clusters": output["stats"]["num_clusters"],
        "words": wc(mega_summary),
        "summary": mega_summary,
    }

    print(f"[MEGA] total_clusters={output['stats']['num_clusters']} | words={wc(mega_summary)}")

    # ------------------------------------------------------------
    # Save JSON
    # ------------------------------------------------------------
    OUTPUT_FILE.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nSaved output to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
