# `/cluster_incremental_n8n` Endpoint Documentation

**POST** `/cluster_incremental_n8n`

Optimized incremental clustering endpoint for n8n integration with OpenSearch.

---

## Flow Description

**Where do centroid embeddings come from?**
- Backend calculates them when clusters are created (average of article embeddings in the cluster).
- Backend returns centroids to n8n in the response (updated_centroid_embedding for matched clusters, centroid_embedding for new clusters).
- n8n stores them in OpenSearch.
- On subsequent requests, n8n retrieves centroids from OpenSearch and sends them back to the backend.

**First Run (Fresh):**
- Backend → Creates clusters → Returns centroids → n8n stores in OpenSearch

**Subsequent Runs:**
n8n retrieves centroids from OpenSearch → Sends to backend → Backend matches → Returns updates → n8n updates OpenSearch

**Fresh/new summarization (no existing clusters)**
- Send cluster_centroids: [] (empty array).
- The endpoint handles this (line 286-287): logs a warning and proceeds.
- All articles create new clusters (no matching occurs).
- The response includes new_clusters with their centroids.
- n8n stores these new clusters in OpenSearch for future incremental runs.

**Summary**
- Centroids come from the backend (calculated from cluster embeddings).
- n8n stores them in OpenSearch and retrieves them for subsequent requests.
- Fresh start: send cluster_centroids: []; all articles create new clusters.
- The endpoint is designed to handle both scenarios (existing clusters and fresh start).

---

## Request (Minimal)

```json
{
  "request_id": "req_001",
  "articles": [
    {
      "id": "article_001",
      "title": "Article Title",
      "body": "Article body text...",
      "language": "en"
    }
  ],
  "cluster_centroids": [
    {
      "cluster_id": "cluster_uuid_123",
      "centroid_embedding": [0.123, -0.456, ...]
    }
  ]
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `articles` (array): List of articles to cluster (min 1)
  - `id` (string): Article ID
  - `title` (string): Article title
  - `body` (string): Article body
  - `language` (string): Language code
- `cluster_centroids` (array): List of cluster centroids (can be empty)
  - `cluster_id` (string): Cluster UUID
  - `centroid_embedding` (array): 384-dim vector (384 floats)

**Optional Fields:**
- `similarity_threshold` (float): Minimum similarity to match (default: 0.7, range: 0.0-1.0)
- `min_cluster_size` (int): Minimum size for new clusters (default: 2, min: 1)
- `current_article_count` (int): Current article count per centroid (for accurate updates)

---

## Response (Minimal)

```json
{
  "request_id": "req_001",
  "total_articles": 1,
  "matched_articles": 0,
  "new_clusters_created": 1,
  "new_articles_in_new_clusters": 1,
  "article_matches": [
    {
      "article_id": "article_001",
      "is_new_cluster": true,
      "new_cluster_id": "cluster_uuid_789"
    }
  ],
  "matched_cluster_updates": [],
  "new_clusters": [
    {
      "cluster_id": "cluster_uuid_789",
      "article_ids": ["article_001"],
      "article_count": 1,
      "centroid_embedding": [0.234, -0.567, ...],
      "created_at": "2025-01-15T12:00:00Z"
    }
  ],
  "total_existing_clusters": 1,
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `total_articles` (int): Total articles processed
- `matched_articles` (int): Articles matched to existing clusters
- `new_clusters_created` (int): Number of new clusters created
- `new_articles_in_new_clusters` (int): Articles in newly created clusters
- `article_matches` (array): Per-article matching results
  - `article_id` (string): Article ID
  - `is_new_cluster` (boolean): Whether article created new cluster
  - `new_cluster_id` (string, optional): New cluster ID if created
  - `matched_cluster_id` (string, optional): Matched cluster ID if matched
  - `similarity_score` (float, optional): Similarity score if matched
- `matched_cluster_updates` (array): Delta updates for matched clusters
  - `cluster_id` (string): Cluster ID
  - `articles_added` (array): New article IDs added
  - `updated_centroid_embedding` (array): Updated centroid (384-dim)
  - `new_article_count` (int): Updated count
- `new_clusters` (array): Newly created clusters
  - `cluster_id` (string): Cluster UUID
  - `article_ids` (array): Article IDs in cluster
  - `article_count` (int): Number of articles
  - `centroid_embedding` (array): Centroid (384-dim)
  - `created_at` (string): ISO timestamp
- `total_existing_clusters` (int): Total clusters provided in request
- `processed_at` (string): ISO timestamp

**Optional Response Fields:**
- `processing_time_ms` (int): Processing time in milliseconds

---

## Key Features

- **Minimal Payload**: Only centroids sent (~1.5KB per cluster vs ~4KB full)
- **Fast Network Transfer**: ~20-50ms vs ~200-500ms
- **Scalable**: Works with thousands of clusters
- **Efficient**: n8n only updates what changed
- **Delta Updates**: Returns only changes, not full cluster data
