"""
full_pipeline_inspector.py
==========================

End-to-end inspection runner for the LLM news pipeline.

This script exercises:
- Embedding + clustering (SBERT + HDBSCAN)
- Cluster summarization (LLaMA)
- LDA keyword extraction
- LLaMA category assignment (with and without LDA)
- Category-level summarization (agreement-only)

This script is for DEVELOPMENT, DEBUGGING, and DEMONSTRATION only.
It is NOT part of the API.
"""

from pathlib import Path
import json
from collections import defaultdict

from clustering.cluster_pipeline import cluster_articles
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from topic_labeling.lda_pipeline import generate_lda_labels_for_cluster
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from llm_engine.summarizer_llama import summarize_category_with_llama


# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
INPUT_FILE = BASE_DIR / "data" / "input" / "m2_articles_1.json"
OUTPUT_FILE = BASE_DIR / "data" / "output" / "M2_articles_full_pipeline_inspector_1.json"

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------

def word_count(text: str) -> int:
    return len(text.split())


# ---------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------

def process_file(path: Path):
    with path.open("r", encoding="utf-8") as f:
        articles = json.load(f)

    articles = [
        a for a in articles
        if isinstance(a, dict) and a.get("language", "en") == "en"
    ]

    article_payloads = [
        {
            "id": a["id"],
            "title": a.get("title", ""),
            "body": a.get("body", ""),
        }
        for a in articles
    ]

    clusters = cluster_articles(
        articles=article_payloads,
        method="hdbscan",
    )

    results = []
    category_to_cluster_summaries = defaultdict(list)
    category_counts = defaultdict(int)

    # ---------------- Cluster-level processing ----------------

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]

        cluster_articles_list = [
            a for a in article_payloads if a["id"] in article_ids
        ]

        combined_text = " ".join(
            f"{a['title']}. {a['body']}".strip()
            for a in cluster_articles_list
        )

        summary = summarize_cluster_with_llama(
            text=combined_text,
            language="en",
        )

        lda_result = generate_lda_labels_for_cluster(
            cluster={
                "cluster_id": cluster_id,
                "articles": cluster_articles_list,
            },
            num_topics=3,
        )

        lda_keywords = lda_result.get("lda_labels", [])

        category_no_lda = generate_cluster_label_with_llama(
            cluster_summary=summary,
            article_count=len(cluster_articles_list),
            use_lda=False,
        )

        category_with_lda = generate_cluster_label_with_llama(
            cluster_summary=summary,
            article_count=len(cluster_articles_list),
            lda_keywords=lda_keywords,
            use_lda=True,
        )

        # Only collect for category summaries when both agree
        if category_no_lda == category_with_lda:
            category_to_cluster_summaries[category_with_lda].append(summary)
            category_counts[category_with_lda] += 1

        results.append({
            "cluster_id": cluster_id,
            "article_ids": article_ids,
            "article_titles": [a["title"] for a in cluster_articles_list],
            "cluster_summary": summary,
            "summary_word_count": word_count(summary),
            "lda_keywords": lda_keywords,
            "category_llama_only": category_no_lda,
            "category_llama_with_lda": category_with_lda,
        })

    # ---------------- Category-level summaries ----------------

    category_summaries = []

    for category, summaries in category_to_cluster_summaries.items():
        combined = " ".join(summaries)

        category_summary = summarize_category_with_llama(
            text=combined,
            num_clusters=len(summaries),
            language="en",
        )

        category_summaries.append({
            "category": category,
            "cluster_count": len(summaries),
            "category_summary": category_summary,
            "summary_word_count": word_count(category_summary),
        })

    # ---------------- Final output ----------------

    output = {
        "input_file": path.name,
        "total_articles": len(article_payloads),
        "total_clusters": len(results),
        "category_distribution": dict(category_counts),
        "clusters": results,
        "category_summaries": category_summaries,
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Processed {path.name}")


# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------

def main():
    if not INPUT_FILE.exists():
        print(f"Input file not found: {INPUT_FILE}")
        return

    process_file(INPUT_FILE)
    print("Full pipeline inspection complete.")


if __name__ == "__main__":
    main()
