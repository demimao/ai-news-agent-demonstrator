# 1. Generate embeddings
Run:
```bash
python -m clustering.generate_article_embeddings
```
---
# 2. Run HDBSCAN clustering

This computes the clusters and writes two output files.

Generated files:
- data/clustered/hdbscan_clusters.json
- data/clustered/hdbscan_probabilities.json

Run:
```bash
python -m clustering.run_hdbscan
```
---
# 3. Extract representative articles for each cluster
The script selects one representative article per cluster based on the highest cluster membership probability.

Generated file:
- data/clustered/representatives.json

```bash
python -m clustering.extract_representatives_clusters
```
---
# 4. Label clusters using LLaMA
Based on the representative titles, each cluster is assigned one of the predefined categories.

Generated file:
- data/clustered/cluster_labels.json

Run:
```bash
python -m clustering.cluster_labeler
```
---
# 5. Final output overview
After completing all steps, the folder data/clustered should contain:
- hdbscan_clusters.json
- hdbscan_probabilities.json
- representatives.json
- cluster_labels.json

These four files represent the complete output of the clustering pipeline.