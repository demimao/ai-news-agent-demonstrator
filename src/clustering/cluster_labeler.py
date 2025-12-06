import json
import os
import asyncio
from llm_engine.topic_labeler_llama import LlamaTopicLabeler

INPUT_PATH = "data/clustered/representatives.json"
OUTPUT_PATH = "data/clustered/cluster_labels.json"


def load_representatives():
    with open(INPUT_PATH, "r", encoding="utf8") as f:
        return json.load(f)


def save_output(data):
    os.makedirs("data/clustered", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf8") as f:
        json.dump(data, f, indent=2)


async def classify_cluster(labeler, title):
    """
    Nutzt die LlamaTopicLabeler async Methode label_topics()
    """
    result = await labeler.label_topics(title)

    primary = result.get("primary_category", "news")

    return primary, result


async def main_async():
    reps = load_representatives()
    labeler = LlamaTopicLabeler()

    results = []

    for item in reps:
        cid = item["cluster_id"]
        title = item["title"]

        print(f"Labeling cluster {cid}: {title[:60]}...")

        primary_category, full_result = await classify_cluster(labeler, title)

        results.append({
            "cluster_id": cid,
            "representative_id": item["id"],
            "title": title,
            "assigned_category": primary_category,
            "llm_raw_result": full_result,
            "cluster_probability": item["cluster_probability"]
        })

    save_output(results)
    print("\nDone. Saved cluster labels to:", OUTPUT_PATH)
    print("Assigned categories:", {r["assigned_category"] for r in results})


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
