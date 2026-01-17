# Incremental Clustering Endpoints

## Overview

Three new endpoints have been added to support incremental clustering and cluster management.

## Endpoints

### 1. `/cluster_incremental` - Incremental Clustering

**Purpose**: Cluster new articles by matching them to existing clusters instead of re-clustering from scratch.

**Endpoint**: `POST /cluster_incremental`

**Request**:
```json
{
  "request_id": "req_123",
  "articles": [
    {"id": "art1", "title": "...", "body": "...", "language": "en"}
  ],
  "similarity_threshold": 0.7,
  "use_existing_clusters": true,
  "min_cluster_size": 2
}
```

**Response**:
```json
{
  "request_id": "req_123",
  "total_articles": 10,
  "matched_articles": 7,
  "new_articles": 3,
  "clusters": [
    {
      "cluster_id": "550e8400-...",
      "article_ids": ["art1", "art2"],
      "is_new": false,
      "matched_from": "existing_cluster_id",
      "article_count": 2
    }
  ],
  "total_existing_clusters": 45,
  "processed_at": "2024-01-01T12:00:00"
}
```

**Features**:
- Summarizes articles first (prevents truncation)
- Matches to existing clusters using cosine similarity
- Creates new clusters for unmatched articles
- Updates cluster centroids automatically
- Returns matching statistics

---

### 2. `/cluster_maintenance` - Cluster Maintenance

**Purpose**: Perform maintenance operations on clusters (merge, archive, cleanup).

**Endpoint**: `POST /cluster_maintenance`

**Request**:
```json
{
  "request_id": "maint_001",
  "operation": "all",  // "merge", "archive", "cleanup", or "all"
  "similarity_threshold": 0.85,
  "days_inactive": 30
}
```

**Response**:
```json
{
  "request_id": "maint_001",
  "operation": "all",
  "merges": [
    {
      "cluster_id_1": "cluster_1",
      "cluster_id_2": "cluster_2",
      "similarity": 0.87,
      "merged_cluster_id": "cluster_1",
      "merged_article_count": 15
    }
  ],
  "archived": {
    "archived_cluster_ids": ["cluster_10", "cluster_11"],
    "total_archived": 2
  },
  "duplicates_merged": [
    ["cluster_5", "cluster_6"]
  ],
  "processed_at": "2024-01-01T12:00:00"
}
```

**Operations**:
- **merge**: Merge similar clusters (similarity >= threshold)
- **archive**: Archive clusters inactive for N days
- **cleanup**: Merge duplicate clusters (very high similarity)
- **all**: Perform all operations

**Safety**:
- Creates backups before major changes
- Archives instead of deleting
- Tracks parent clusters for merged clusters

---

### 3. `/cluster_stats` - Cluster Statistics

**Purpose**: Get comprehensive statistics about stored clusters.

**Endpoint**: `GET /cluster_stats?request_id=stats_001`

**Response**:
```json
{
  "request_id": "stats_001",
  "total_clusters": 150,
  "active_clusters": 145,
  "archived_clusters": 5,
  "total_articles": 1250,
  "avg_cluster_size": 8.62,
  "size_distribution": [
    {"size_range": "1-5", "count": 50, "total_articles": 150},
    {"size_range": "6-10", "count": 60, "total_articles": 480},
    {"size_range": "11-20", "count": 25, "total_articles": 375},
    {"size_range": "21+", "count": 10, "total_articles": 245}
  ],
  "category_distribution": [
    {
      "category": "Global Politics",
      "cluster_count": 45,
      "total_articles": 380,
      "avg_cluster_size": 8.44
    }
  ],
  "recent_activity": {
    "clusters_created_last_7_days": 12,
    "clusters_updated_last_7_days": 35
  },
  "storage_info": {
    "storage_type": "json",
    "total_clusters": 150,
    "index_available": true
  },
  "processed_at": "2024-01-01T12:00:00"
}
```

**Statistics Provided**:
- Total clusters (active, archived)
- Total articles across all clusters
- Average cluster size
- Size distribution (buckets)
- Category distribution
- Recent activity (last 7 days)
- Storage metadata

---

## Scheduled Maintenance

### Manual Script

Run maintenance manually:
```bash
python -m clustering.scheduled_maintenance
```

### Cron Job Setup

Add to crontab for daily maintenance at 2 AM:
```bash
0 2 * * * cd /path/to/project && python -m clustering.scheduled_maintenance
```

### Dry Run

Test what would be done without making changes:
```bash
python -m clustering.scheduled_maintenance --dry-run
```

### Custom Parameters

```bash
python -m clustering.scheduled_maintenance \
  --merge-threshold 0.85 \
  --archive-days 30 \
  --cleanup-threshold 0.95
```
---

## Usage Examples

### Example 1: Incremental Clustering

```python
import requests

response = requests.post("http://localhost:8000/cluster_incremental", json={
    "request_id": "req_001",
    "articles": [
        {"id": "art1", "title": "Climate Summit", "body": "...", "language": "en"}
    ],
    "similarity_threshold": 0.7,
    "use_existing_clusters": True
})

result = response.json()
print(f"Matched {result['matched_articles']} articles")
print(f"Created {result['new_articles']} new articles")
```

### Example 2: Daily Maintenance

```python
# Via API
response = requests.post("http://localhost:8000/cluster_maintenance", json={
    "request_id": "daily_maint",
    "operation": "all",
    "similarity_threshold": 0.85,
    "days_inactive": 30
})

# Or via script
# python -m clustering.scheduled_maintenance
```

### Example 3: Check Statistics

```python
response = requests.get("http://localhost:8000/cluster_stats")
stats = response.json()
print(f"Active clusters: {stats['active_clusters']}")
print(f"Total articles: {stats['total_articles']}")
```

---

## Integration Notes

### With Existing Endpoints

- `/cluster_summary` - Can be updated to use incremental mode
- `/summarize_clustered` - Can be updated to use incremental mode
- All endpoints work with stored clusters

