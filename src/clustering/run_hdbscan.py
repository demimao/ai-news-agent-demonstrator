import json
import numpy as np
import hdbscan
import os

INPUT_PATH = "data/article_embeddings.json"
OUTPUT_DIR = "data/clustered"
CLUSTER_OUTPUT = f"{OUTPUT_DIR}/hdbscan_clusters.json"
PROB_OUTPUT = f"{OUTPUT_DIR}/hdbscan_probabilities.json"


def load_embeddings(path=INPUT_PATH):
    with open(path, "r", encoding="utf8") as f:
        data = json.load(f)
    vectors = np.array([item["embedding"] for item in data])
    return data, vectors


def main():
    print("Loading embeddings...")
    data, X = load_embeddings()

    print("Running HDBSCAN clustering...")

    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=4,
        min_samples=2,
        metric="euclidean",
        cluster_selection_method="leaf"
    )

    labels = clusterer.fit_predict(X)
    probabilities = clusterer.probabilities_.tolist()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Saving probabilities to: {PROB_OUTPUT}")
    with open(PROB_OUTPUT, "w", encoding="utf8") as f:
        json.dump(probabilities, f, indent=2)

    print("Building output JSON...")

    cleaned_output = []
    for item, label, prob in zip(data, labels, probabilities):
        cleaned_output.append({
            "id": item.get("id"),
            "title": item.get("title"),
            "cluster_id": int(label),
            "cluster_probability": float(prob),
            "is_noise": bool(label == -1)
        })

    with open(CLUSTER_OUTPUT, "w", encoding="utf8") as f:
        json.dump(cleaned_output, f, indent=2)

    print(f"\nDone. Saved clusters to: {CLUSTER_OUTPUT}")
    print(f"Clusters found: {set(labels)}")
    print(f"Noise points: {(labels == -1).sum()}")


if __name__ == "__main__":
    main()

