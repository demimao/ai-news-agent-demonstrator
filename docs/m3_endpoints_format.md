# M3 Endpoints - Request & Response Formats

**Purpose:** Lightweight endpoint formats optimized for n8n integration with minimal required fields to reduce latency.

---

## 1. `/summarize_with_style_plain`

**POST** `/summarize_with_style_plain`

Styles cluster or mega summaries with requested writing style, output format, and institutional tone.

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "summary": "Cluster or mega summary text to style...",
  "writing_style": "journalistic",
  "output_format": "bullet_points",
  "institutional": false
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `summary` (string): Cluster or mega summary text to style (min 1 character)

**Optional Fields:**
- `writing_style` (string): "journalistic" | "academic" | "executive" | "linkedin" (default: none)
- `output_format` (string): "paragraph" | "bullet_points" | "tldr" | "sections" (default: none)
- `institutional` (boolean): Use institutional tone (default: false, frontend uses as switch)
- `article_ids` (array): Article IDs associated with summary

**Note:** If no style/format/institutional=false, returns summary as-is (no rewriting).

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "styled_summary": "Styled summary text...",
  "writing_style": "journalistic",
  "output_format": "bullet_points",
  "institutional": false,
  "article_ids": ["article_001", "article_002"],
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `styled_summary` (string): Styled summary text (or original if no styling applied)
- `writing_style` (string, optional): Writing style applied (if any)
- `output_format` (string, optional): Output format applied (if any)
- `institutional` (boolean): Whether institutional tone was applied
- `article_ids` (array, optional): Article IDs if provided
- `processed_at` (string): ISO timestamp

---

## 2. `/topic_label`

**POST** `/topic_label`

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "summary": "Cluster or article summary text..."
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `summary` (string): Summary text to label (min 1 character)

**Optional Fields:**
- `article_ids` (array): Article IDs associated with summary
- `max_words` (int): Maximum words in label (default: 4, range: 1-10)

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "topic_label": "Climate Change Summit",
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `topic_label` (string): Generated topic label (max 4 words)
- `processed_at` (string): ISO timestamp

**Optional Response Fields:**
- `article_ids` (array): Article IDs if provided
- `summary_length` (int): Length of input summary
- `max_words` (int): Maximum words used

---

## 3. `/keywords`

**POST** `/keywords`

Extracts LDA and TF-IDF keywords from cluster or mega summaries.

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "summary": "Cluster or mega summary text to extract keywords from..."
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `summary` (string): Cluster or mega summary text (min 1 character)

**Optional Fields:**
- `extract_lda` (boolean): Extract LDA keywords (default: true)
- `extract_tfidf` (boolean): Extract TF-IDF keywords (default: true)
- `num_topics` (int): Number of LDA topics (default: 3, range: 1-10)
- `words_per_topic` (int): Words per LDA topic (default: 3)
- `top_k` (int): Number of TF-IDF keywords (default: 5, range: 1-50)
- `article_ids` (array): Article IDs associated with summary

**Note:** At least one extraction method (LDA or TF-IDF) must be enabled.

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "lda_keywords": ["climate", "change", "summit", "emissions", "agreement"],
  "tfidf_keywords": ["climate", "emissions", "summit", "agreement", "carbon"],
  "article_ids": ["article_001", "article_002"],
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `lda_keywords` (array, optional): LDA keywords if `extract_lda=true`
- `tfidf_keywords` (array, optional): TF-IDF keywords if `extract_tfidf=true`
- `article_ids` (array, optional): Article IDs if provided
- `processed_at` (string): ISO timestamp

---

## 4. `/category_label`

**POST** `/category_label`

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "summary": "Cluster or article summary text...",
  "article_count": 1
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `summary` (string): Summary text to categorize (min 1 character)
- `article_count` (int): Number of articles (min 1)

**Optional Fields:**
- `article_ids` (array): Article IDs associated with summary
- `lda_keywords` (array): LDA keywords for better classification
- `use_lda` (boolean): Use LDA keywords if provided (default: true)
- `is_noise_cluster` (boolean): Whether this is a noise cluster (default: false)
- `cluster_id` (int): Cluster ID if applicable

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "category": "Global Politics",
  "article_count": 1,
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `category` (string): One of: "Global Politics", "Economics", "Sports", "Events", "General News"
- `article_count` (int): Number of articles
- `processed_at` (string): ISO timestamp

**Optional Response Fields:**
- `article_ids` (array): Article IDs if provided
- `cluster_id` (int): Cluster ID if provided
- `summary_length` (int): Length of input summary
- `used_lda` (boolean): Whether LDA keywords were used
- `is_noise_cluster` (boolean): Whether treated as noise cluster

---

## 5. `/cluster_incremental_n8n`

### Flow Description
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

**POST** `/cluster_incremental_n8n`

### Request (Minimal)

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

### Response (Minimal)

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

## 6. `/cluster_articles_n8n`

**POST** `/cluster_articles_n8n`

Lightweight clustering endpoint for n8n integration. Performs clustering on articles and returns cluster assignments with centroids. No summarization, keywords, or labels - just clustering.

### Request (Minimal)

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

**Optional Fields:**
- `min_cluster_size` (int): Minimum cluster size for HDBSCAN (default: 2, min: 1)
- `method` (string): Clustering method - "hdbscan" or "kmeans" (default: "hdbscan")

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "total_articles": 1,
  "total_clusters": 1,
  "clusters": [
    {
      "cluster_id": 0,
      "article_ids": ["article_001"],
      "article_count": 1,
      "centroid_embedding": [0.123, -0.456, ...]
    }
  ],
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `total_articles` (int): Total articles processed
- `total_clusters` (int): Number of clusters created
- `clusters` (array): List of clusters
  - `cluster_id` (int): Cluster ID (0-based)
  - `article_ids` (array): Article IDs in this cluster
  - `article_count` (int): Number of articles in cluster
  - `centroid_embedding` (array): Centroid vector (384-dim) for similarity matching
- `processed_at` (string): ISO timestamp

**Note:** 
- Articles are translated to English and summarized before clustering
- Centroids are normalized vectors suitable for cosine similarity matching
- Use this endpoint for clustering only; use other endpoints for summarization, keywords, or labels

**OpenSearch Integration: (this part is for my understanding of the flow so I know what to do next)**
- n8n receives this response from the backend
- n8n transforms each cluster in `clusters` array and stores it in OpenSearch
- OpenSearch document structure:
  ```json
  {
    "cluster_id": "uuid_123",  // n8n generates UUID (or uses cluster_id as string)
    "centroid_embedding": [0.123, -0.456, ...],  // 384-dim vector
    "article_ids": ["article_001"],
    "article_count": 1,
    "status": "active",
    "created_at": "2025-01-15T12:00:00Z",
    "last_updated": "2025-01-15T12:00:00Z",
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "embedding_dimension": 384
  }
  ```
- n8n adds metadata (status, timestamps, embedding_model) before storing
- Each cluster becomes one OpenSearch document (indexed by cluster_id)

---

## 7. `/cluster_maintenance`

**POST** `/cluster_maintenance`

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "operation": "merge"
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `operation` (string): One of: "merge", "archive", "cleanup", "all"

**Optional Fields:**
- `similarity_threshold` (float): Similarity threshold for merge/cleanup (default: 0.85, range: 0.0-1.0)
- `days_inactive` (int): Days inactive for archive (default: 30, min: 1)

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "operation": "merge",
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `operation` (string): Operation performed
- `processed_at` (string): ISO timestamp

**Conditional Response Fields:**
- `merges` (array): Merge results if operation includes "merge"
  - `cluster_id_1` (string): First cluster ID
  - `cluster_id_2` (string): Second cluster ID
  - `similarity` (float): Similarity score
  - `merged_cluster_id` (string): ID of merged cluster
  - `merged_article_count` (int): Total articles in merged cluster
- `archived` (object): Archive results if operation includes "archive"
  - `archived_cluster_ids` (array): List of archived cluster IDs
  - `total_archived` (int): Number of clusters archived
- `duplicates_merged` (array): Duplicate merge pairs if operation includes "cleanup"
  - Array of tuples: `[cluster_id_1, cluster_id_2]`

---

## 7. `/cluster_stats`

**GET** `/cluster_stats`

### Request (Minimal)

```
GET /cluster_stats?request_id=req_001
```

**Query Parameters:**
- `request_id` (string, optional): Request identifier (default: "stats_request")

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "total_clusters": 150,
  "active_clusters": 145,
  "archived_clusters": 5,
  "total_articles": 1250,
  "avg_cluster_size": 8.62,
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Request identifier
- `total_clusters` (int): Total clusters (active + archived)
- `active_clusters` (int): Number of active clusters
- `archived_clusters` (int): Number of archived clusters
- `total_articles` (int): Total articles across all active clusters
- `avg_cluster_size` (float): Average articles per cluster
- `processed_at` (string): ISO timestamp

**Additional Response Fields:**
- `size_distribution` (array): Cluster size distribution
  - `size_range` (string): Size range (e.g., "1-5", "6-10", "11-20", "21+")
  - `count` (int): Number of clusters in range
  - `total_articles` (int): Total articles in range
- `category_distribution` (array): Category statistics
  - `category` (string): Category name
  - `cluster_count` (int): Number of clusters
  - `total_articles` (int): Total articles
  - `avg_cluster_size` (float): Average cluster size
- `recent_activity` (object): Activity in last 7 days
  - `clusters_created_last_7_days` (int): Clusters created
  - `clusters_updated_last_7_days` (int): Clusters updated
- `storage_info` (object): Storage metadata
  - `storage_type` (string): Storage type ("json" or "postgresql")
  - `total_clusters` (int): Total clusters
  - `index_available` (boolean): Whether index is available

---

## 8. `/evaluate/cluster`

**POST** `/evaluate/cluster`

Evaluates cluster summaries using LLM judges. Returns 4 metrics on a 1-5 scale.

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "cluster_summary": "Summary text of the cluster...",
  "source_articles": [
    "First article text...",
    "Second article text...",
    "Third article text..."
  ],
  "drop_fallbacks": true
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `cluster_summary` (string): Summary text to evaluate (min 1 character)
- `source_articles` (array): List of article texts (min 1 article)

**Optional Fields:**
- `drop_fallbacks` (boolean): Exclude fallback judges from aggregation (default: true)
- `cluster_id` (string): Cluster ID for tracking
- `category` (string): Category name
- `article_ids` (array): Article IDs corresponding to source_articles

**Note:** Always uses all 3 judges (qwen, mistral, gemma) automatically. Scores are aggregated across successful judges.

### Response (Minimal)

**Response:**
```json
{
  "request_id": "req_001",
  "status": "partial",
  "num_judges_used": 2,
  "scores": {
    "coherence": 4.25,
    "consistency": 4.5,
    "relevance": 4.0,
    "fluency": 4.75
  },
  "individual_results": [
    {
      "model": "qwen",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 5,
        "relevance": 4,
        "fluency": 5
      },
      "error": null
    },
    {
      "model": "mistral",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 4,
        "relevance": 4,
        "fluency": 4
      },
      "error": null
    },
    {
      "model": "gemma",
      "status": "fallback",
      "scores": null,
      "error": "Model unavailable"
    }
  ],
  "error_reasons": ["gemma: Model unavailable"],
  "article_ids": ["article_001", "article_002", "article_003"],
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `status` (string): "success" | "partial" | "fallback"
- `num_judges_used` (int): Number of judges used in aggregation (0-3, always attempts 3)
- `scores` (object): Averaged scores (float, 1-5 scale) - always present (aggregated or fallback 3.0)
  - `coherence` (float): Logical flow and structure
  - `consistency` (float): Factual consistency with source
  - `relevance` (float): Relevance to source articles
  - `fluency` (float): Language quality and readability
- `individual_results` (array): Per-judge results (always present, 3 judges)
  - Each item contains: `model`, `status` ("success" | "repaired" | "fallback"), `scores`, `error`
- `error_reasons` (array, optional): List of error messages from failed judges (format: `["model: error"]`)
- `article_ids` (array, optional): Article IDs if provided
- `processed_at` (string): ISO timestamp

---

## 9. `/evaluate/mega`

**POST** `/evaluate/mega`

Evaluates mega summaries using LLM judges. Returns 4 metrics on a 1-5 scale.

### Request (Minimal)

```json
{
  "request_id": "req_001",
  "mega_summary": "Mega summary text combining all clusters...",
  "cluster_summaries": {
    "cluster_1": "First cluster summary...",
    "cluster_2": "Second cluster summary...",
    "cluster_3": "Third cluster summary..."
  },
  "drop_fallbacks": true
}
```

**Required Fields:**
- `request_id` (string): Request identifier
- `mega_summary` (string): Mega summary text to evaluate (min 1 character)
- `cluster_summaries` (object): Dict mapping cluster_id -> summary_text (min 1 cluster)

**Optional Fields:**
- `drop_fallbacks` (boolean): Exclude fallback judges from aggregation (default: true)
- `cluster_article_ids` (object): Map cluster_id -> article_ids (e.g., `{"cluster_1": ["article_1", "article_2"]}`)

**Note:** Always uses all 3 judges (qwen, mistral, gemma) automatically. Scores are aggregated across successful judges.

### Response (Minimal)

**Response:**
```json
{
  "request_id": "req_001",
  "status": "partial",
  "num_judges_used": 2,
  "scores": {
    "coherence": 4.25,
    "consistency": 4.5,
    "relevance": 4.0,
    "fluency": 4.75
  },
  "individual_results": [
    {
      "model": "qwen",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 5,
        "relevance": 4,
        "fluency": 5
      },
      "error": null
    },
    {
      "model": "mistral",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 4,
        "relevance": 4,
        "fluency": 4
      },
      "error": null
    },
    {
      "model": "gemma",
      "status": "fallback",
      "scores": null,
      "error": "Model unavailable"
    }
  ],
  "error_reasons": ["gemma: Model unavailable"],
  "article_ids": ["article_001", "article_002", "article_003"],
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `status` (string): "success" | "partial" | "fallback"
- `num_judges_used` (int): Number of judges used in aggregation (0-3, always attempts 3)
- `scores` (object): Averaged scores (float, 1-5 scale) - always present (aggregated or fallback 3.0)
  - `coherence` (float): Logical flow and structure across clusters
  - `consistency` (float): Factual consistency with cluster summaries
  - `relevance` (float): Relevance to cluster summaries
  - `fluency` (float): Language quality and readability
- `individual_results` (array): Per-judge results (always present, 3 judges)
  - Each item contains: `model`, `status` ("success" | "repaired" | "fallback"), `scores`, `error`
- `error_reasons` (array, optional): List of error messages from failed judges (format: `["model: error"]`)
- `cluster_article_ids` (object, optional): Map cluster_id -> article_ids if provided
- `processed_at` (string): ISO timestamp

---

## 10. `/translate/cluster_summary_de`

**POST** `/translate/cluster_summary_de`

Translates cluster summaries from English to German. Adds `summary_de` field to the cluster summary object.

### Request (Minimal)

```json
{
  "payload": {
    "cluster_summary": {
      "summary": "English cluster summary text...",
      "cluster_id": "cluster_001",
      "article_ids": ["article_001", "article_002"]
    }
  }
}
```

**Required Fields:**
- `payload` (object): Full payload object containing cluster summary
- `payload.cluster_summary` (object): Cluster summary object
- `payload.cluster_summary.summary` (string): English summary text to translate

**Note:** If `summary` is empty, `summary_de` will be set to empty string.

### Response (Minimal)

```json
{
  "payload": {
    "cluster_summary": {
      "summary": "English cluster summary text...",
      "summary_de": "Deutsche Cluster-Zusammenfassung...",
      "cluster_id": "cluster_001",
      "article_ids": ["article_001", "article_002"]
    }
  }
}
```

**Response Fields:**
- `payload` (object): Same payload structure as request
- `payload.cluster_summary.summary_de` (string): German translation of the summary

**Note:** All other fields in the payload are preserved unchanged. Only `summary_de` is added/updated.

---

## 11. `/translate/mega_summary_de`

**POST** `/translate/mega_summary_de`

Translates mega summaries and their constituent cluster summaries from English to German. Adds `summary_de` fields to both mega summary and all cluster summaries.

**Recommendation:**
- If the frontend already has the English summaries (e.g., from a previous endpoint call), you don't need to return them again — return only summary_de.
- If the frontend needs both languages or doesn't have English cached, return both.
- Hence, you can decide to take out "summary" and leave only "sumamry_de" or not in the request format, based on that you have.

### Request (Minimal)

```json
{
  "payload": {
    "mega_summary": {
      "summary": "English mega summary text..."
    },
    "cluster_summaries": {
      "cluster_1": {
        "summary": "First cluster summary in English..."
      },
      "cluster_2": {
        "summary": "Second cluster summary in English..."
      }
    }
  }
}
```

**Required Fields:**
- `payload` (object): Full payload object
- `payload.mega_summary` (object): Mega summary object
- `payload.mega_summary.summary` (string): English mega summary text to translate

**Optional Fields:**
- `payload.cluster_summaries` (object): Dictionary mapping cluster_id -> cluster object
- `payload.cluster_summaries[cluster_id].summary` (string): English cluster summary text to translate

**Note:** If `cluster_summaries` is not provided, only the mega summary is translated. Empty summaries result in empty `summary_de` fields.

### Response (Minimal)

```json
{
  "payload": {
    "mega_summary": {
      "summary": "English mega summary text...",
      "summary_de": "Deutsche Mega-Zusammenfassung..."
    },
    "cluster_summaries": {
      "cluster_1": {
        "summary": "First cluster summary in English...",
        "summary_de": "Erste Cluster-Zusammenfassung auf Deutsch..."
      },
      "cluster_2": {
        "summary": "Second cluster summary in English...",
        "summary_de": "Zweite Cluster-Zusammenfassung auf Deutsch..."
      }
    }
  }
}
```

**Response Fields:**
- `payload` (object): Same payload structure as request
- `payload.mega_summary.summary_de` (string): German translation of mega summary
- `payload.cluster_summaries[cluster_id].summary_de` (string): German translation of each cluster summary

**Note:** All other fields in the payload are preserved unchanged. Only `summary_de` fields are added/updated.

---

## Evaluation Metrics Explanation

### Coherence (1-5)
- **5**: Excellent logical flow, clear structure, easy to follow
- **4**: Good flow with minor gaps
- **3**: Acceptable but some structural issues
- **2**: Poor flow, hard to follow
- **1**: Very poor, incoherent

### Consistency (1-5)
- **5**: Perfectly consistent with source, no contradictions
- **4**: Mostly consistent, minor discrepancies
- **3**: Generally consistent with some issues
- **2**: Several inconsistencies
- **1**: Major contradictions with source

### Relevance (1-5)
- **5**: Highly relevant, captures all key points
- **4**: Mostly relevant, minor omissions
- **3**: Generally relevant but missing some points
- **2**: Partially relevant, missing key information
- **1**: Not relevant to source

### Fluency (1-5)
- **5**: Excellent language, natural and readable
- **4**: Good language with minor issues
- **3**: Acceptable but some awkward phrasing
- **2**: Poor language quality
- **1**: Very poor, unreadable

### Judge Models
- **qwen** Qwen model
- **mistral**: Mistral model
- **gemma**: Gemma model

### Aggregation and Fallback Mode

**Multi-Judge Aggregation:**
- Always uses all 3 judges automatically: qwen, mistral, gemma
- Scores are averaged across successful judges
- Each judge returns individual status: `success`, `repaired`, or `fallback`

**Fallback Handling:**
- If `drop_fallbacks=true` (default): Judges with `status="fallback"` are excluded from aggregation
- If all judges fail/fallback: Returns default scores (3.0 for each metric) with `status="fallback"`
- If some judges succeed: Returns averaged scores with `status="partial"`

**Error Reasons:**
- `error_reasons` contains list of error messages from failed judges
- Format: `["model_name: error message", ...]`
- Only present if one or more judges failed

---

## Article Schema (Shared)

All endpoints that accept articles use this minimal schema:

```json
{
  "id": "string",        // Required: Unique article ID
  "title": "string",     // Required: Article title
  "body": "string",      // Required: Article body text
  "language": "string"   // Required: Language code ("en", "de", etc.)
}
```

**Optional Fields:**
- `source` (string): Source URL/name
- `published_at` (string): ISO 8601 timestamp

---

## Notes for n8n Integration

1. **Minimal Payloads**: Only send required fields to reduce network latency
2. **Batch Processing**: Process multiple articles in single requests when possible
3. **Error Handling**: All endpoints return HTTP 400/500 with error details
4. **Timestamps**: All responses include `processed_at` ISO timestamp
5. **Request IDs**: Use unique `request_id` for tracking and debugging
6. **Optional Fields**: Omit optional fields if not needed to reduce payload size

---

## Performance Tips

- **Translation**: Articles are automatically translated to English before processing
- **Caching**: Consider caching embeddings and summaries when reprocessing
- **Parallel Processing**: Backend processes articles in parallel (5 workers)
- **Minimal Centroids**: For `/cluster_incremental_n8n`, only send centroids (not full cluster data)
- **Evaluation Latency**: ~2-5 seconds per evaluation (depends on judge model)
- **Multi-Judge Aggregation**: ~2-5 seconds × number of judges (parallel execution recommended)
- **Evaluation Caching**: Consider caching evaluation results for identical inputs
- **Fallback Mode**: Automatically handles judge failures with default scores (3.0 per metric)