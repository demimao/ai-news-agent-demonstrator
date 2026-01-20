# OpenSearch Integration for Incremental Clustering

## How It Would Work with OpenSearch

### Current Implementation (JSON Files)
- Reads clusters from `data/clusters/clusters.json`
- Matches articles using cosine similarity on centroid embeddings
- Saves clusters back to JSON file

### With OpenSearch Integration

**OpenSearch would replace the JSON file storage** - same logic, different storage backend.

---

## OpenSearch Index Structure

### Cluster Document Schema

```json
{
  "cluster_id": "550e8400-e29b-41d4-a716-446655440000",
  "centroid_embedding": {
    "type": "knn_vector",
    "dimension": 384,
    "method": {
      "name": "hnsw",
      "space_type": "cosinesimilarity"
    }
  },
  "article_ids": ["art1", "art2", "art3"],
  "article_count": 3,
  "cluster_summary": "Summary text...",
  "topic_label": "US Election Coverage",
  "category": "Global Politics",
  "keywords": {
    "lda": ["election", "voting"],
    "tfidf": ["presidential", "turnout"]
  },
  "status": "active",  // "active" or "archived"
  "created_at": "2024-01-01T10:00:00Z",
  "last_updated": "2024-01-15T14:30:00Z",
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "embedding_dimension": 384
}
```

---

## How `/cluster_incremental` Would Work

### Step 1: Load Existing Clusters
```python
# Query OpenSearch for active clusters
query = {
    "query": {
        "term": {"status": "active"}
    },
    "size": 10000  # Or use scroll API for large datasets
}

clusters = opensearch_client.search(index="clusters", body=query)
```

### Step 2: Match New Articles to Clusters
```python
# For each new article embedding, use k-NN search
match_query = {
    "size": 5,  # Top 5 similar clusters
    "query": {
        "knn": {
            "centroid_embedding": {
                "vector": article_embedding.tolist(),
                "k": 5
            }
        }
    },
    "filter": {
        "term": {"status": "active"}
    }
}

similar_clusters = opensearch_client.search(
    index="clusters", 
    body=match_query
)

# Check if similarity >= threshold (0.7)
if similar_clusters["hits"][0]["_score"] >= similarity_threshold:
    # Match article to this cluster
    cluster_id = similar_clusters["hits"][0]["_id"]
```

### Step 3: Update Cluster in OpenSearch
```python
# Add article to cluster, update centroid
update_body = {
    "script": {
        "source": """
            ctx._source.article_ids.add(params.article_id);
            ctx._source.article_count += 1;
            ctx._source.last_updated = params.timestamp;
            // Update centroid: running average
            def old_centroid = ctx._source.centroid_embedding;
            def new_embedding = params.article_embedding;
            def count = ctx._source.article_count;
            def updated_centroid = [];
            for (int i = 0; i < old_centroid.length; i++) {
                updated_centroid[i] = (old_centroid[i] * (count - 1) + new_embedding[i]) / count;
            }
            ctx._source.centroid_embedding = updated_centroid;
        """,
        "params": {
            "article_id": "art_new",
            "article_embedding": article_embedding.tolist(),
            "timestamp": datetime.utcnow().isoformat()
        }
    }
}

opensearch_client.update(
    index="clusters",
    id=cluster_id,
    body=update_body
)
```

### Step 4: Create New Cluster in OpenSearch
```python
# For unmatched articles, create new cluster
new_cluster = {
    "cluster_id": str(uuid.uuid4()),
    "centroid_embedding": article_embedding.tolist(),
    "article_ids": [article_id],
    "article_count": 1,
    "status": "active",
    "created_at": datetime.utcnow().isoformat(),
    "last_updated": datetime.utcnow().isoformat(),
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "embedding_dimension": 384
}

opensearch_client.index(
    index="clusters",
    id=new_cluster["cluster_id"],
    body=new_cluster
)
```

---

## Benefits of OpenSearch

### ✅ Advantages

1. **Native Vector Search**: k-NN search built-in (faster than manual cosine similarity)
2. **Scalability**: Handles millions of clusters efficiently
3. **Concurrency**: Better handling of concurrent requests than file locking
4. **Query Flexibility**: Can filter by status, date, category, etc.
5. **Integration**: Already in your stack (datamodel team uses it)
6. **Performance**: Indexed searches are much faster than loading entire JSON file

### ⚠️ Considerations

1. **Setup**: Need to create index with k-NN mapping
2. **Embedding Dimension**: Must match your embedding model (384 for MiniLM-L6-v2)
3. **Centroid Updates**: Need to handle running average updates (can use Painless scripts)
4. **Migration**: Need to migrate existing JSON clusters to OpenSearch

---

## Integration Points

### What Changes in Code

**Current (`cluster_storage.py`):**
```python
def load_clusters():
    with open("data/clusters/clusters.json") as f:
        return json.load(f)
```

**With OpenSearch:**
```python
def load_clusters():
    response = opensearch_client.search(
        index="clusters",
        body={"query": {"term": {"status": "active"}}}
    )
    return {hit["_id"]: hit["_source"] for hit in response["hits"]["hits"]}
```

**Everything else stays the same:**
- `/cluster_incremental` endpoint logic unchanged
- Matching algorithm unchanged (just uses OpenSearch k-NN instead of manual cosine)
- Cluster update logic unchanged (just saves to OpenSearch instead of JSON)

---

## OpenSearch Index Mapping

```json
{
  "mappings": {
    "properties": {
      "cluster_id": {"type": "keyword"},
      "centroid_embedding": {
        "type": "knn_vector",
        "dimension": 384,
        "method": {
          "name": "hnsw",
          "space_type": "cosinesimilarity",
          "engine": "nmslib"
        }
      },
      "article_ids": {"type": "keyword"},
      "article_count": {"type": "integer"},
      "cluster_summary": {"type": "text"},
      "topic_label": {"type": "keyword"},
      "category": {"type": "keyword"},
      "keywords": {
        "properties": {
          "lda": {"type": "keyword"},
          "tfidf": {"type": "keyword"}
        }
      },
      "status": {"type": "keyword"},
      "created_at": {"type": "date"},
      "last_updated": {"type": "date"},
      "embedding_model": {"type": "keyword"},
      "embedding_dimension": {"type": "integer"}
    }
  }
}
```

---

## Migration Path

### Option 1: Gradual Migration
1. Keep JSON storage as fallback
2. Add OpenSearch storage layer
3. Dual-write to both (during transition)
4. Switch reads to OpenSearch
5. Remove JSON storage

### Option 2: Clean Migration
1. Export all clusters from JSON to OpenSearch (one-time)
2. Update `cluster_storage.py` to use OpenSearch client
3. Deploy new version
4. Remove JSON file code

---

## Summary

**With OpenSearch:**
- Same endpoint logic (`/cluster_incremental`)
- Same matching algorithm (cosine similarity)
- Different storage backend (OpenSearch instead of JSON)
- Better performance and scalability
- Native vector search (k-NN)
- Better concurrency handling

**Integration is straightforward**: Replace file I/O operations with OpenSearch API calls. The clustering logic itself doesn't change.
