# n8n Incremental Clustering API - Request & Response Formats

## Endpoint

**POST** `/cluster_incremental_n8n`

**Purpose:** Optimized incremental clustering endpoint for n8n integration with OpenSearch.

---

## Request Format

### Request Body Schema

```python
class ClusterCentroid(BaseModel):
    """Minimal cluster data for matching."""
    cluster_id: str
    centroid_embedding: List[float]  # 384-dim vector (serialized)
    current_article_count: Optional[int] = None  # Optional but recommended for accurate centroid updates


class IncrementalClusterN8NRequest(BaseModel):
    """Request model for n8n incremental clustering."""
    request_id: str  # Unique request ID for tracking
    articles: List[Article]  # New articles to cluster
    cluster_centroids: List[ClusterCentroid]  # MINIMAL: Only centroids for matching
    similarity_threshold: float = 0.7  # Minimum similarity to match (0.0-1.0)
    min_cluster_size: int = 2  # Minimum size for new clusters
```

### Example Request

```json
{
  "request_id": "n8n_req_20250115_001",
  "articles": [
    {
      "id": "article_001",
      "title": "Breaking: New AI Model Released",
      "body": "A new AI model has been released by OpenAI...",
      "language": "en",
      "source": "tech-news.com",
      "published_at": "2025-01-15T10:00:00Z"
    },
    {
      "id": "article_002",
      "title": "Tech Company Announces Breakthrough",
      "body": "A major tech company announced a breakthrough...",
      "language": "en",
      "source": "tech-news.com",
      "published_at": "2025-01-15T11:00:00Z"
    }
  ],
  "cluster_centroids": [
    {
      "cluster_id": "cluster_uuid_123",
      "centroid_embedding": [0.123, -0.456, 0.789, ...],  // 384 values
      "current_article_count": 5  // Optional but recommended
    },
    {
      "cluster_id": "cluster_uuid_456",
      "centroid_embedding": [0.234, -0.567, 0.890, ...],  // 384 values
      "current_article_count": 3
    }
  ],
  "similarity_threshold": 0.7,
  "min_cluster_size": 2
}
```

### Request Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `request_id` | string | ✅ Yes | Unique identifier for tracking |
| `articles` | array | ✅ Yes | List of articles to process |
| `cluster_centroids` | array | ✅ Yes | List of cluster centroids (can be empty) |
| `similarity_threshold` | float | No (default: 0.7) | Minimum cosine similarity to match (0.0-1.0) |
| `min_cluster_size` | int | No (default: 2) | Minimum articles per new cluster |

**Article Schema:**
```json
{
  "id": "string",           // Required: Unique article ID
  "title": "string",        // Required: Article title
  "body": "string",         // Required: Article body text
  "language": "string",     // Required: Language code (e.g., "en", "de")
  "source": "string",       // Optional: Source URL/name
  "published_at": "string"  // Optional: ISO 8601 timestamp
}
```

**ClusterCentroid Schema:**
```json
{
  "cluster_id": "string",              // Required: Cluster UUID
  "centroid_embedding": [float, ...],  // Required: 384-dim vector
  "current_article_count": int         // Optional: Current article count (recommended)
}
```

---

## Response Format

### Response Body Schema

```python
class ArticleMatch(BaseModel):
    """Information about article matching."""
    article_id: str
    matched_cluster_id: Optional[str] = None  # None if no match
    similarity_score: Optional[float] = None  # Cosine similarity if matched
    is_new_cluster: bool = False  # True if article created new cluster
    new_cluster_id: Optional[str] = None  # If is_new_cluster=True


class MatchedClusterUpdate(BaseModel):
    """Update information for a matched cluster."""
    cluster_id: str
    articles_added: List[str]  # New article IDs added
    updated_centroid_embedding: List[float]  # Updated centroid (384-dim)
    new_article_count: int  # Updated count


class NewCluster(BaseModel):
    """Newly created cluster."""
    cluster_id: str
    article_ids: List[str]
    article_count: int
    centroid_embedding: List[float]  # 384-dim
    cluster_summary: Optional[str] = None
    created_at: str  # ISO timestamp


class IncrementalClusterN8NResponse(BaseModel):
    """Response model for n8n incremental clustering."""
    request_id: str
    total_articles: int
    matched_articles: int  # Articles matched to existing clusters
    new_clusters_created: int  # Number of new clusters created
    new_articles_in_new_clusters: int  # Articles in newly created clusters
    article_matches: List[ArticleMatch]  # Per-article matching results
    matched_cluster_updates: List[MatchedClusterUpdate]  # Updates for matched clusters
    new_clusters: List[NewCluster]  # Newly created clusters (full data)
    total_existing_clusters: int  # Total clusters provided in request
    processed_at: str  # ISO timestamp
    processing_time_ms: Optional[int] = None  # Processing time in milliseconds
```

### Example Response

```json
{
  "request_id": "n8n_req_20250115_001",
  "total_articles": 2,
  "matched_articles": 1,
  "new_clusters_created": 1,
  "new_articles_in_new_clusters": 1,
  "article_matches": [
    {
      "article_id": "article_001",
      "matched_cluster_id": "cluster_uuid_123",
      "similarity_score": 0.85,
      "is_new_cluster": false,
      "new_cluster_id": null
    },
    {
      "article_id": "article_002",
      "matched_cluster_id": null,
      "similarity_score": 0.45,
      "is_new_cluster": true,
      "new_cluster_id": "cluster_uuid_789"
    }
  ],
  "matched_cluster_updates": [
    {
      "cluster_id": "cluster_uuid_123",
      "articles_added": ["article_001"],
      "updated_centroid_embedding": [0.125, -0.451, 0.792, ...],  // Updated centroid (384-dim)
      "new_article_count": 6  // Old count (5) + new articles (1)
    }
  ],
  "new_clusters": [
    {
      "cluster_id": "cluster_uuid_789",
      "article_ids": ["article_002"],
      "article_count": 1,
      "centroid_embedding": [0.234, -0.567, 0.890, ...],  // 384-dim
      "cluster_summary": null,
      "created_at": "2025-01-15T12:00:00Z"
    }
  ],
  "total_existing_clusters": 2,
  "processed_at": "2025-01-15T12:00:00Z",
  "processing_time_ms": 1250
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `request_id` | string | Echo of request ID |
| `total_articles` | int | Total articles processed |
| `matched_articles` | int | Articles matched to existing clusters |
| `new_clusters_created` | int | Number of new clusters created |
| `new_articles_in_new_clusters` | int | Articles in newly created clusters |
| `article_matches` | array | Per-article matching results |
| `matched_cluster_updates` | array | **Delta updates** for matched clusters (n8n merges these) |
| `new_clusters` | array | **Full data** for newly created clusters |
| `total_existing_clusters` | int | Total clusters provided in request |
| `processed_at` | string | ISO 8601 timestamp |
| `processing_time_ms` | int | Processing time in milliseconds |

---

## Matching Algorithm

### Cosine Similarity

The endpoint uses **cosine similarity** to match articles to clusters:

```python
cosine_similarity = dot_product / (norm1 * norm2)
```

Where:
- `dot_product = np.dot(article_embedding, centroid)`
- `norm1 = np.linalg.norm(article_embedding)`
- `norm2 = np.linalg.norm(centroid)`

**Result:** Returns a value between -1 and 1 (typically 0-1 for normalized embeddings):
- **1.0** = Identical vectors
- **0.7+** = Similar (default threshold)
- **0.0** = Orthogonal/uncorrelated

**Matching Logic:**
- Article matches cluster if: `similarity >= similarity_threshold` (default: 0.7)
- Best match is selected (highest similarity score)
- If no match above threshold, article creates new cluster

---

## n8n Workflow

### Step 1: Fetch Cluster Centroids from OpenSearch

```javascript
// n8n OpenSearch Query Node
{
  "index": "clusters",
  "body": {
    "query": {
      "bool": {
        "must": [
          { "term": { "status": "active" } },
          { 
            "range": {
              "last_updated": {
                "gte": "now-30d"  // Only recent clusters
              }
            }
          }
        ]
      }
    },
    "_source": ["cluster_id", "centroid_embedding", "article_count"],  // Minimal fields
    "size": 1000
  }
}
```

### Step 2: Prepare Request

```javascript
// n8n Code Node
const clusterCentroids = $input.all().map(item => ({
  cluster_id: item.json._source.cluster_id || item.json._id,
  centroid_embedding: item.json._source.centroid_embedding,
  current_article_count: item.json._source.article_count || null
}));

const newArticles = $input.all().map(item => ({
  id: item.json.id,
  title: item.json.title,
  body: item.json.body,
  language: item.json.language || "en",
  source: item.json.source,
  published_at: item.json.published_at
}));

return {
  request_id: `n8n_${Date.now()}`,
  articles: newArticles,
  cluster_centroids: clusterCentroids,
  similarity_threshold: 0.7,
  min_cluster_size: 2
};
```

### Step 3: Call Backend Endpoint

```javascript
// n8n HTTP Request Node
POST http://backend:8000/cluster_incremental_n8n
Content-Type: application/json

// Body from previous step
```

### Step 4: Update Matched Clusters in OpenSearch

```javascript
// n8n Code Node - Process Response
const response = $input.first().json;

// For each matched cluster update:
for (const update of response.matched_cluster_updates) {
  // 1. Fetch full cluster from OpenSearch
  const fullCluster = await fetchCluster(update.cluster_id);
  
  // 2. Merge updates
  fullCluster.article_ids.push(...update.articles_added);
  fullCluster.article_count = update.new_article_count;
  fullCluster.centroid_embedding = update.updated_centroid_embedding;
  fullCluster.last_updated = new Date().toISOString();
  fullCluster.last_article_added_at = new Date().toISOString();
  
  // 3. Update in OpenSearch
  await updateCluster(update.cluster_id, fullCluster);
}

// Insert new clusters
for (const cluster of response.new_clusters) {
  // Insert into OpenSearch (full cluster data)
  await insertCluster(cluster);
}
```

---

## Error Responses

### 400 Bad Request

```json
{
  "detail": "Articles list cannot be empty"
}
```

```json
{
  "detail": "similarity_threshold must be between 0.0 and 1.0"
}
```

```json
{
  "detail": "min_cluster_size must be at least 1"
}
```

### 500 Internal Server Error

```json
{
  "detail": "Failed to generate embeddings: [error message]"
}
```

```json
{
  "detail": "Incremental clustering failed: [error message]"
}
```

---

## Performance Notes

### Payload Sizes

- **Request (1000 clusters):** ~1.5 MB (centroids only) vs ~4 MB (full clusters)
- **Response (5 matched, 2 new):** ~10 KB (deltas + new clusters)

### Expected Latency

- **Network transfer:** 20-50ms (minimal centroids) vs 200-500ms (full clusters)
- **Per article processing:** ~200-500ms (summarization + embedding + matching)
- **Batch of 10 articles:** ~2-5 seconds total
- **Batch of 100 articles:** ~20-50 seconds total

### Optimization Tips

1. **Filter clusters:** Only send active + recent clusters (last 30 days)
2. **Provide current_article_count:** More accurate centroid updates
3. **Batch processing:** Process multiple articles in one request
4. **Cache embeddings:** Cache article embeddings if reprocessing

---

## Key Differences from `/cluster_incremental`

| Aspect | `/cluster_incremental` | `/cluster_incremental_n8n` |
|--------|------------------------|---------------------------|
| **Cluster Source** | Loads from file storage | Receives from n8n (OpenSearch) |
| **Request Payload** | N/A (local file) | Minimal centroids (~1.5KB/cluster) |
| **Response Format** | Full cluster objects | Delta updates + new clusters |
| **Storage** | Saves to file system | Returns updates (n8n saves to OpenSearch) |
| **Use Case** | Direct backend usage | n8n orchestration |
| **Cosine Similarity** | ✅ Yes | ✅ Yes (same algorithm) |

---

## Testing

### Minimal Test Request

```bash
curl -X POST http://localhost:8000/cluster_incremental_n8n \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_001",
    "articles": [
      {
        "id": "test_article_1",
        "title": "Test Article",
        "body": "This is a test article body.",
        "language": "en"
      }
    ],
    "cluster_centroids": [],
    "similarity_threshold": 0.7,
    "min_cluster_size": 1
  }'
```

### Expected Response

```json
{
  "request_id": "test_001",
  "total_articles": 1,
  "matched_articles": 0,
  "new_clusters_created": 1,
  "new_articles_in_new_clusters": 1,
  "article_matches": [
    {
      "article_id": "test_article_1",
      "matched_cluster_id": null,
      "similarity_score": 0.0,
      "is_new_cluster": true,
      "new_cluster_id": "cluster_uuid_..."
    }
  ],
  "matched_cluster_updates": [],
  "new_clusters": [
    {
      "cluster_id": "cluster_uuid_...",
      "article_ids": ["test_article_1"],
      "article_count": 1,
      "centroid_embedding": [...],
      "cluster_summary": null,
      "created_at": "2025-01-15T12:00:00Z"
    }
  ],
  "total_existing_clusters": 0,
  "processed_at": "2025-01-15T12:00:00Z",
  "processing_time_ms": 1234
}
```

---

## Summary

- ✅ Uses **cosine similarity** for matching (same as `/cluster_incremental`)
- ✅ **Minimal payload:** Only centroids sent (~1.5KB/cluster)
- ✅ **Delta updates:** Returns only changes for matched clusters
- ✅ **Full data:** Returns complete objects for new clusters
- ✅ **Scalable:** Works with thousands of clusters
- ✅ **Fast:** ~20-50ms network transfer vs ~200-500ms with full clusters
