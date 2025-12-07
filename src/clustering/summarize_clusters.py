import json
import os
import asyncio
from llm_engine.summarizer_llama import LlamaSummarizer

CLUSTERS_PATH = "data/clustered/hdbscan_clusters.json"
LABELS_PATH = "data/clustered/cluster_labels.json"
ARTICLE_FILES = ["src/m2_articles_1.json", "src/m2_articles_2.json"]
OUTPUT_PATH = "data/clustered/cluster_summaries.json"


def load_cluster_assignments():
    with open(CLUSTERS_PATH, "r", encoding="utf8") as f:
        return json.load(f)


def load_cluster_labels():
    # FIX: correctly load JSON array instead of iterating over file lines
    with open(LABELS_PATH, "r", encoding="utf8") as f:
        data = json.load(f)

    return {item["cluster_id"]: item["assigned_category"] for item in data}


def load_all_articles():
    articles = {}
    for path in ARTICLE_FILES:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf8") as f:
            for item in json.load(f):
                articles[item["id"]] = item
    return articles


def build_cluster_text(article_ids, article_source):
    texts = []
    for aid in article_ids:
        art = article_source.get(aid)
        if not art:
            continue
        body = art.get("body") or art.get("text") or ""
        if body.strip():
            texts.append(body)
    return "\n\n".join(texts)


async def summarize_cluster(summarizer, text):
    prompt = (
        "Summarize the following cluster of related news articles in 4–5 sentences. "
        "Focus only on the shared topic and key facts.\n\n"
        + text
    )
    return (await summarizer.summarize(prompt)).strip()


async def main_async():
    print("Loading assignments...")
    assignments = load_cluster_assignments()

    print("Loading labels...")
    labels = load_cluster_labels()

    print("Loading article texts...")
    articles = load_all_articles()

    summarizer = LlamaSummarizer()
    results = {}

    # Group article_ids by cluster
    clusters = {}
    for item in assignments:
        cid = item["cluster_id"]
        if cid == -1:
            continue  # ignore noise
        clusters.setdefault(cid, []).append(item["id"])

    for cid, ids in clusters.items():
        print(f"Summarizing cluster {cid} ({len(ids)} articles)...")

        full_text = build_cluster_text(ids, articles)
        summary = await summarize_cluster(summarizer, full_text)

        results[cid] = {
            "cluster_id": cid,
            "category": labels.get(cid, "Unknown"),
            "article_ids": ids,
            "summary": summary
        }

    os.makedirs("data/clustered", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf8") as f:
        json.dump(list(results.values()), f, indent=2)

    print("Saved summaries to:", OUTPUT_PATH)


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
