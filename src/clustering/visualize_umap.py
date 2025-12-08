import json
import numpy as np
from umap import UMAP
import matplotlib.pyplot as plt
import os
# pyright: reportGeneralTypeIssues=false

CLUSTER_PATH = "data/clustered/hdbscan_clusters.json"
EMBED_PATH = "data/article_embeddings.json"
OUTPUT_PATH = "data/clustered/umap_plot.png"


def load_clusters():
    with open(CLUSTER_PATH, "r", encoding="utf8") as f:
        return json.load(f)


def load_embeddings():
    with open(EMBED_PATH, "r", encoding="utf8") as f:
        data = json.load(f)
    return {item["id"]: item["embedding"] for item in data}


def main():
    print("Loading data...")

    clusters = load_clusters()
    embeddings = load_embeddings()

    X = []
    y = []

    for item in clusters:
        emb = embeddings.get(item["id"])
        if emb is None:
            continue

        X.append(emb)
        y.append(item["cluster_id"])

    X = np.array(X)
    y = np.array(y)

    print("Running UMAP (2D reduction)...")

    reducer = UMAP(n_neighbors=15, min_dist=0.1, metric="euclidean")
    X_umap = reducer.fit_transform(X)

    print("Plotting...")

    plt.figure(figsize=(10, 8))
    scatter = plt.scatter(
        X_umap[:, 0],  # type: ignore[index]
        X_umap[:, 1],  # type: ignore[index]
        c=y,
        cmap="tab20",
        s=25,
        alpha=0.85
    )
    plt.colorbar(scatter, label="Cluster ID")
    plt.title("UMAP Visualization of HDBSCAN Clusters")

    os.makedirs("data/clustered", exist_ok=True)
    plt.savefig(OUTPUT_PATH, dpi=300)
    plt.close()

    print(f"UMAP visualization saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
