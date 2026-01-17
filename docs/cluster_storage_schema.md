# Cluster Storage Schema Design

## Overview

This document defines the schema for storing clusters to enable incremental clustering. Clusters are stored persistently so that new articles can be matched to existing clusters instead of re-clustering from scratch.

## Design Principles

1. **Persistent Cluster IDs**: Use UUIDs instead of integer IDs to avoid conflicts
2. **Centroid-based Matching**: Store cluster centroids (average embeddings) for fast similarity matching
3. **Representative Articles**: Store top representative articles for each cluster
4. **Metadata Tracking**: Track creation time, last update, article count, etc.
5. **Versioning**: Support cluster evolution over time
6. **Archive Support**: Allow archiving stale clusters

## Schema Definition

### Cluster Document

```python
{
    # Unique identifier
    "cluster_id": str,  # UUID v4 (e.g., "550e8400-e29b-41d4-a716-446655440000")
    
    # Embedding data (for matching)
    "centroid_embedding": List[float],  # Average embedding vector (384-dim for all-MiniLM-L6-v2)
    "embedding_model": str,  # Model name used (e.g., "sentence-transformers/all-MiniLM-L6-v2")
    "embedding_dim": int,  # Dimension of embeddings (384)
    
    # Article data
    "article_ids": List[str],  # All article IDs in this cluster
    "article_count": int,  # Current number of articles
    "representative_article_ids": List[str],  # Top 3-5 most representative articles
    "representative_embeddings": Optional[List[List[float]]],  # Embeddings of representatives
    
    # Summaries and labels
    "cluster_summary": str,  # Current cluster summary
    "topic_label": Optional[str],  # Topic label (e.g., "Global Climate Summit")
    "category": Optional[str],  # Category (e.g., "Global Politics")
    "subcategory": Optional[str],  # Subcategory/topic label
    
    # Keywords
    "keywords": {
        "lda": List[str],  # LDA topic keywords
        "tfidf": List[str],  # TF-IDF keywords
    },
    
    # Metadata
    "created_at": str,  # ISO 8601 timestamp
    "last_updated": str,  # ISO 8601 timestamp
    "last_article_added_at": Optional[str],  # ISO 8601 timestamp of last article addition
    
    # Status
    "status": str,  # "active" | "archived" | "merged"
    "is_noise": bool,  # Whether this is a noise cluster
    
    # Clustering metadata
    "clustering_method": str,  # "hdbscan" | "kmeans" | "incremental"
    "min_cluster_size": int,  # Minimum cluster size used
    
    # Versioning
    "version": int,  # Increment on major changes (centroid update, merge, etc.)
    "parent_cluster_ids": Optional[List[str]],  # If merged, IDs of parent clusters
    
    # Statistics
    "total_articles_ever": int,  # Total articles that have been in this cluster (including removed)
    "match_count": int,  # Number of times articles were matched to this cluster
}
```

## Storage Options

### Option 1: JSON File Storage (Recommended for MVP)

**Pros:**
- Simple to implement
- No database dependencies
- Easy to inspect and debug
- Version control friendly

**Cons:**
- Not ideal for high concurrency
- File locking needed for writes
- Slower for large numbers of clusters

**File Structure:**
```
data/clusters/
  ├── clusters.json          # Main cluster storage
  ├── clusters_archive.json  # Archived clusters
  ├── clusters_backup/       # Versioned backups
  │   ├── clusters_2024-01-01.json
  │   └── clusters_2024-01-02.json
  └── index.json             # Fast lookup index (cluster_id -> file position)
```

### Option 2: SQLite Database (Future Enhancement)

**Pros:**
- Better concurrency support
- Query capabilities
- ACID transactions
- Can add indexes for fast lookups

**Cons:**
- More complex setup
- Requires SQL schema management

**Table Structure:**
```sql
CREATE TABLE clusters (
    cluster_id TEXT PRIMARY KEY,
    centroid_embedding BLOB,  -- Serialized numpy array
    embedding_model TEXT,
    embedding_dim INTEGER,
    article_ids TEXT,  -- JSON array
    article_count INTEGER,
    representative_article_ids TEXT,  -- JSON array
    cluster_summary TEXT,
    topic_label TEXT,
    category TEXT,
    keywords TEXT,  -- JSON object
    created_at TEXT,
    last_updated TEXT,
    status TEXT,
    version INTEGER,
    -- ... other fields
);

CREATE INDEX idx_status ON clusters(status);
CREATE INDEX idx_last_updated ON clusters(last_updated);
```

### Option 3: PostgreSQL with pgvector (Future Enhancement)

**Pros:**
- Native vector similarity search
- Excellent performance for large datasets
- Full SQL capabilities

**Cons:**
- Requires PostgreSQL setup
- More infrastructure complexity

## Implementation Plan

### Phase 1: JSON Storage (Current)
- Simple file-based storage
- Suitable for MVP and testing
- Easy to migrate to database later

### Phase 2: SQLite (Future)
- When cluster count grows (>1000 clusters)
- Better performance and concurrency

### Phase 3: PostgreSQL (Future)
- For production scale
- Vector similarity search with pgvector

## Cluster Matching Strategy

### Matching Algorithm

1. **Embed New Article**: Generate embedding for new article summary
2. **Find Nearest Clusters**: 
   - Calculate cosine similarity to all active cluster centroids
   - Return top-k candidates (e.g., top 5)
3. **Threshold Check**:
   - If best match > threshold (e.g., 0.7), assign to cluster
   - Else, create new cluster
4. **Update Centroid**: Running average when article added

### Similarity Calculation

```python
def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Calculate cosine similarity between two vectors."""
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    return dot_product / (norm1 * norm2) if norm1 > 0 and norm2 > 0 else 0.0
```

### Centroid Update Formula

When adding article with embedding `new_embedding` to cluster with:
- Current centroid: `centroid`
- Current article count: `n`

New centroid = `(centroid * n + new_embedding) / (n + 1)`

## Cluster Lifecycle

1. **Created**: New cluster created from unmatched articles
2. **Active**: Cluster is active and accepting new articles
3. **Updated**: Articles added, centroid recalculated
4. **Merged**: Cluster merged with similar cluster
5. **Archived**: Cluster archived (no longer accepting new articles)
6. **Deleted**: Cluster removed (rare, usually archived instead)

## Example Cluster Document

```json
{
    "cluster_id": "550e8400-e29b-41d4-a716-446655440000",
    "centroid_embedding": [0.123, -0.456, 0.789, ...],  // 384 floats
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "embedding_dim": 384,
    "article_ids": ["art_001", "art_002", "art_003"],
    "article_count": 3,
    "representative_article_ids": ["art_001", "art_002"],
    "cluster_summary": "Global leaders gathered at the climate summit...",
    "topic_label": "Global Climate Summit",
    "category": "Global Politics",
    "subcategory": "Climate Change",
    "keywords": {
        "lda": ["climate", "summit", "emissions"],
        "tfidf": ["climate", "summit", "carbon", "emissions"]
    },
    "created_at": "2024-01-01T12:00:00Z",
    "last_updated": "2024-01-01T15:30:00Z",
    "last_article_added_at": "2024-01-01T15:30:00Z",
    "status": "active",
    "is_noise": false,
    "clustering_method": "incremental",
    "min_cluster_size": 2,
    "version": 1,
    "parent_cluster_ids": null,
    "total_articles_ever": 3,
    "match_count": 2
}
```

## Index File (for Fast Lookup)

```json
{
    "clusters_by_status": {
        "active": ["cluster_id_1", "cluster_id_2", ...],
        "archived": ["cluster_id_10", ...]
    },
    "clusters_by_category": {
        "Global Politics": ["cluster_id_1", "cluster_id_5", ...],
        "Economics": ["cluster_id_2", ...]
    },
    "last_updated": "2024-01-01T15:30:00Z",
    "total_clusters": 150,
    "active_clusters": 145,
    "archived_clusters": 5
}
```

## Migration Strategy

1. **Start with JSON storage** (simple, fast to implement)
2. **Add versioning** (backup before major changes)
3. **Add indexing** (for faster lookups)
4. **Migrate to SQLite** (when needed for performance)
5. **Consider PostgreSQL** (for production scale)

## Next Steps

1. Implement JSON-based cluster storage
2. Add cluster loading/saving functions
3. Implement centroid calculation and update logic
4. Add cluster matching function
5. Add cluster maintenance (merge, archive)
