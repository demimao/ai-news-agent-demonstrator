import json
import os
import asyncio
from llm_engine.topic_labeler_llama import LlamaTopicLabeler

# Input and output paths
INPUT_PATH = "data/clustered/representatives.json"
OUTPUT_PATH = "data/clustered/cluster_labels.json"

# Allowed target categories for the model
CATEGORIES = {
    "global politics",
    "news",
    "economics",
    "technology",
    "sports"
}


def load_representatives():
    """
    Loads the representative articles for each cluster.
    Each representative is the most typical article inside its cluster.
    """
    with open(INPUT_PATH, "r", encoding="utf8") as f:
        return json.load(f)


def save_output(data):
    """
    Saves the final cluster labels to the clustered folder.
    """
    os.makedirs("data/clustered", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf8") as f:
        json.dump(data, f, indent=2)


async def classify_cluster(labeler, title):
    """
    Sends the article title to the LlamaTopicLabeler.
    Returns the normalized primary category and the full structured LLM output.
    """
    try:
        result = await labeler.label_topics(title)
    except Exception as e:
        print("LLM error occurred. Using fallback:", e)
        return "news", {"primary_category": "news", "secondary_tags": [], "confidence": "0.0"}

    category = result.get("primary_category", "news")
    category = category.lower().strip()

    # If the category is invalid, fall back to news
    if category not in CATEGORIES:
        category = "news"

    return category, result


async def main_async():
    """
    Processes all clusters one by one and assigns a topic label.
    Uses the representative article of each cluster as input to the model.
    """
    reps = load_representatives()
    labeler = LlamaTopicLabeler()

    results = []

    for item in reps:
        cid = item["cluster_id"]
        title = item["title"]

        print(f"Labeling cluster {cid}: {title[:60]}...")

        assigned_category, full_result = await classify_cluster(labeler, title)

        # Save the output for this cluster
        results.append({
            "cluster_id": cid,
            "representative_id": item["id"],
            "title": title,
            "assigned_category": assigned_category,
            "cluster_probability": item["cluster_probability"],
            "llm_raw_result": full_result
        })

    # Save all labeled clusters
    save_output(results)
    print("")
    print("Done. Cluster labels saved to:", OUTPUT_PATH)
    print("Assigned categories:", {r["assigned_category"] for r in results})


def main():
    """
    Entry point for running the asynchronous labeling workflow.
    """
    asyncio.run(main_async())


if __name__ == "__main__":
    main()

