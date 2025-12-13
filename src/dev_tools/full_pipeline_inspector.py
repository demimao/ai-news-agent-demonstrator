"""
full_pipeline_inspector.py
==========================

End-to-end inspection runner for the LLM news pipeline.

This script exercises:
- Embedding + clustering (SBERT + HDBSCAN)
- Noise handling
- Cluster summarization (LLaMA)
- LDA keyword extraction
- LLaMA category assignment (with and without LDA)
- Length control verification

Input:
- JSON files in data/input/M2_articles/

Output:
- Rich JSON reports in data/output/M2_articles/

This script is for DEVELOPMENT, DEBUGGING, and DEMONSTRATION only.
It is NOT part of the API.
"""

from pathlib import Path
import json

from clustering.cluster_pipeline import cluster_articles
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from topic_labeling.lda_pipeline import generate_lda_labels_for_cluster
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama


# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
INPUT_FILE = BASE_DIR / "data" / "input" / "m2_articles_1.json"
OUTPUT_FILE = BASE_DIR / "data" / "output" / "M2_articles_full_pipeline_inspector.json"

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
    category_counts = {}

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        article_ids = cluster["article_ids"]
        is_noise = cluster_id == -1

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
            is_noise_cluster=(cluster_id == -1),
        )

        category_with_lda = generate_cluster_label_with_llama(
            cluster_summary=summary,
            article_count=len(cluster_articles_list),
            lda_keywords=lda_keywords,
            use_lda=True,
            is_noise_cluster=(cluster_id == -1),
        )

        category_counts[category_with_lda] = (
            category_counts.get(category_with_lda, 0) + 1
        )

        results.append({
            "cluster_id": cluster_id,
            "is_noise_cluster": is_noise,
            "article_ids": article_ids,
            "article_titles": [a["title"] for a in cluster_articles_list],
            "cluster_summary": summary,
            "summary_word_count": word_count(summary),
            "lda_keywords": lda_keywords,
            "category_llama_only": category_no_lda,
            "category_llama_with_lda": category_with_lda,
        })

    output = {
        "input_file": path.name,
        "total_articles": len(article_payloads),
        "total_clusters": len(results),
        "category_distribution": category_counts,
        "clusters": results,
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
