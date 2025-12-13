import json
import numpy as np
import os

BASE_DIR = "data/clustered"

CLUSTER_PATH = f"{BASE_DIR}/hdbscan_clusters.json"
PROB_PATH = f"{BASE_DIR}/hdbscan_probabilities.json"
EMBED_PATH = "data/article_embeddings.json"
OUTPUT_PATH = f"{BASE_DIR}/representatives.json"


def load_clusters():
    with open(CLUSTER_PATH, "r", encoding="utf8") as f:
        return json.load(f)


def load_embeddings():
    with open(EMBED_PATH, "r", encoding="utf8") as f:
        data = json.load(f)
    return {item["id"]: item["embedding"] for item in data}


def extract_representatives():
    clusters = load_clusters()
    embeddings = load_embeddings()

    cluster_groups = {}
    for item in clusters:
        cid = item["cluster_id"]
        if cid == -1:
            continue
        cluster_groups.setdefault(cid, []).append(item)

    print("Gefundene Cluster:", list(cluster_groups.keys()))

    representatives = []

    for cid, items in cluster_groups.items():
        for item in items:
            item["embedding"] = embeddings.get(item["id"])

        # Sort by cluster_probability (descending)
        items_sorted = sorted(
            items,
            key=lambda x: x["cluster_probability"],
            reverse=True
        )

        best = items_sorted[0]

        representatives.append({
            "cluster_id": cid,
            "id": best["id"],
            "title": best["title"],
            "cluster_probability": best["cluster_probability"]
        })

    os.makedirs(BASE_DIR, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf8") as f:
        json.dump(representatives, f, indent=2)

    print(f"Representatives gespeichert unter: {OUTPUT_PATH}")


if __name__ == "__main__":
    extract_representatives()
