# M3 Endpoints - Request & Response Formats

**Purpose:** Lightweight endpoint formats optimized for n8n integration with minimal required fields to reduce latency.

---

## 1. `/summarize_with_style_plain`

**POST** `/summarize_with_style_plain`

### Request (Minimal)

```json
{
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
- `articles` (array): List of articles (min 1)
  - `id` (string): Article ID
  - `title` (string): Article title
  - `body` (string): Article body
  - `language` (string): Language code ("en", "de", etc.)

**Optional Fields:**
- `writing_style` (string): "journalistic" | "academic" | "executive" | "linkedin"
- `output_format` (string): "paragraph" | "bullet_points" | "tldr" | "sections"
- `institutional` (boolean): Use institutional tone (default: false)
- `additional_combinations` (array): Additional style/format combinations (max 3 total)

### Response (Minimal)

```json
{
  "article_ids": ["article_001"],
  "article_count": 1,
  "initial_summary": "Base summary text...",
  "style_format_versions": [
    {
      "rewritten_summary": "Rewritten summary...",
      "institutional": false
    }
  ]
}
```

**Response Fields:**
- `article_ids` (array): List of article IDs processed
- `article_count` (int): Number of articles
- `initial_summary` (string): Base summary before rewriting
- `style_format_versions` (array): List of rewritten summaries
  - `rewritten_summary` (string): Rewritten text
  - `institutional` (boolean): Whether institutional tone was used
  - `writing_style` (string, optional): Writing style used
  - `output_format` (string, optional): Output format used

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
- `articles` (array): List of articles (min 1)
  - `id` (string): Article ID
  - `title` (string): Article title
  - `body` (string): Article body
  - `language` (string): Language code

**Optional Fields:**
- `extract_lda` (boolean): Extract LDA keywords (default: true)
- `extract_tfidf` (boolean): Extract TF-IDF keywords (default: true)
- `num_topics` (int): Number of LDA topics (default: 3, range: 1-10)
- `words_per_topic` (int): Words per LDA topic (default: 3)
- `top_k` (int): Number of TF-IDF keywords (default: 5, range: 1-50)
- `cluster_id` (int): Cluster ID if applicable

### Response (Minimal)

```json
{
  "request_id": "req_001",
  "article_ids": ["article_001"],
  "article_count": 1,
  "processed_at": "2025-01-15T12:00:00Z"
}
```

**Response Fields:**
- `request_id` (string): Echo of request ID
- `article_ids` (array): List of article IDs processed
- `article_count` (int): Number of articles
- `processed_at` (string): ISO timestamp

**Conditional Response Fields:**
- `lda_keywords` (array): LDA keywords if `extract_lda=true`
- `tfidf_keywords` (array): TF-IDF keywords if `extract_tfidf=true`
- `lda_topics` (array): Detailed LDA topics if `extract_lda=true`
- `cluster_id` (int): Cluster ID if provided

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

## 6. `/cluster_maintenance`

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
