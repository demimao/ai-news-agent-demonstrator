# Testing Guide for New Endpoints

## Overview

This guide helps you test all the newly implemented endpoints before handing over to the n8n team.

## Prerequisites

1. **API Server Running**
   ```bash
   ./start_server.sh
   # or
   uvicorn src.api.main:app --reload --port 8000
   ```

2. **Test Data**
   - File: `data/input/m2_articles_1_test.json`
   - Contains: 2 articles (lightweight, perfect for testing)
   - Format: Standard article JSON with `id`, `title`, `body`, `language`

3. **Ollama Running**
   - Make sure Ollama is running and LLaMA model is available
   ```bash
   ollama serve
   ```

## Quick Test

Run the comprehensive test script:

```bash
python tests/test_new_endpoints_comprehensive.py
```

This will test all endpoints:
- ✅ `/cluster_incremental` - Incremental clustering
- ✅ `/cluster_stats` - Statistics
- ✅ `/cluster_maintenance` - Maintenance operations
- ✅ `/topic_label` - Topic labeling
- ✅ `/keywords` - Keyword extraction
- ✅ `/category_label` - Category labeling

## Expected Output

The script will:
1. Check API health
2. Load test articles
3. Test each endpoint individually
4. Run a full workflow test (clustering → labeling)
5. Show pass/fail status for each test

Example output:
```
================================================================================
COMPREHENSIVE ENDPOINT TEST SUITE
================================================================================
API Base URL: http://localhost:8000
Test Data: data/input/m2_articles_1_test.json

✅ API server is running
✅ Loaded 2 articles

✅ Topic label: 'National Guard Shooting' (3.45s)
✅ LDA keywords: 5, TF-IDF keywords: 10 (2.12s)
✅ Category: 'news' (4.23s)
✅ Clusters: 1, Matched: 0, New: 2 (45.67s)
```

## Manual Testing

If you prefer to test endpoints manually:

### 1. Test Incremental Clustering

```bash
curl -X POST "http://localhost:8000/cluster_incremental" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_001",
    "articles": [
      {
        "id": "test_1",
        "title": "Test Article",
        "body": "Article content here...",
        "language": "en"
      }
    ],
    "similarity_threshold": 0.7,
    "use_existing_clusters": false,
    "min_cluster_size": 2
  }'
```

### 2. Test Topic Labeling

```bash
curl -X POST "http://localhost:8000/topic_label" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_topic_001",
    "cluster_summary": "Summary of cluster articles...",
    "article_ids": ["article_1", "article_2"],
    "max_words": 10
  }'
```

### 3. Test Keywords Extraction

```bash
curl -X POST "http://localhost:8000/keywords" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_keywords_001",
    "articles": [
      {
        "id": "article_1",
        "title": "Title",
        "body": "Body text..."
      }
    ],
    "article_ids": ["article_1"],
    "num_topics": 3
  }'
```

### 4. Test Category Labeling

```bash
curl -X POST "http://localhost:8000/category_label" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_category_001",
    "cluster_summary": "Summary...",
    "article_ids": ["article_1"],
    "article_count": 1,
    "cluster_id": "cluster_123"
  }'
```

### 5. Test Cluster Statistics

```bash
curl "http://localhost:8000/cluster_stats?request_id=test_stats_001"
```

### 6. Test Cluster Maintenance

```bash
curl -X POST "http://localhost:8000/cluster_maintenance" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_maint_001",
    "operation": "all",
    "similarity_threshold": 0.85,
    "days_inactive": 30
  }'
```

## Testing with Postman/Insomnia

1. Import the endpoints from `http://localhost:8000/docs`
2. Use the test data from `data/input/m2_articles_1_test.json`
3. Test each endpoint individually
4. Test the full workflow:
   - First: `/cluster_incremental` (creates clusters)
   - Then: `/topic_label`, `/keywords`, `/category_label` (use cluster data)

## Expected Response Times

- **Incremental Clustering**: 30-60 seconds (for 2 articles)
- **Topic Labeling**: 3-5 seconds
- **Keywords Extraction**: 2-4 seconds
- **Category Labeling**: 3-5 seconds
- **Cluster Stats**: < 1 second
- **Cluster Maintenance**: 1-3 seconds (if clusters exist)

## Troubleshooting

### API Not Responding
- Check if server is running: `curl http://localhost:8000/health`
- Check server logs for errors
- Verify Ollama is running: `ollama list`

### Timeout Errors
- Increase timeout in test script (default: 300s for clustering)
- Check if LLM calls are taking too long
- Verify Ollama model is loaded: `ollama show llama3`

### Empty Clusters
- Check if articles have sufficient content
- Verify similarity threshold isn't too high
- Check if `min_cluster_size` is appropriate

### Labeling Failures
- Verify cluster summary is not empty
- Check if articles have valid `article_ids`
- Ensure LLM is responding correctly

## Test Data

The test file `m2_articles_1_test.json` contains:
- **2 articles** (lightweight, fast testing)
- **US news topics** (National Guard shooting, Nixon/Watergate)
- **Full article bodies** (for clustering and summarization)

For heavier testing, use:
- `data/input/m2_articles_1.json` (more articles)
- `data/input/m2_articles_2.json` (even more articles)

## Next Steps

After successful testing:
1. ✅ Verify all endpoints return expected data
2. ✅ Check response times are acceptable
3. ✅ Ensure `article_ids` are included in all responses
4. ✅ Test error handling (invalid requests, etc.)
5. ✅ Document any issues or edge cases
6. ✅ Hand over to n8n team with test results

## Integration with n8n

The n8n team can:
1. Use `/cluster_incremental` for live data clustering
2. Call `/topic_label`, `/keywords`, `/category_label` as needed
3. Schedule `/cluster_maintenance` (daily/weekly)
4. Monitor with `/cluster_stats`

All endpoints are ready for production use!
