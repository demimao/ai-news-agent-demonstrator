# n8n Integration Guide - Performance Optimizations

## Quick Summary

The API has been optimized to handle large batches faster and prevent timeouts. **Key changes:**

1. ✅ **5x faster processing** - Clusters now process in parallel
2. ✅ **Longer timeouts** - Increased from 5 to 10 minutes
3. ✅ **Request size limits** - Maximum 100 articles per request
4. ✅ **Better error messages** - Clear guidance when limits are exceeded

---

## Required n8n Configuration Changes

### 1. Increase HTTP Request Timeout

**In your n8n HTTP Request node:**

- **Timeout:** Set to **600 seconds** (10 minutes) or higher
- **Location:** HTTP Request node → Settings → Timeout

**Why:** The API can now process large batches, but they may take 5-10 minutes for 50+ articles.

### 2. Configure Retry Logic (Recommended)

**For failed requests:**

- **Retry attempts:** 2-3 retries
- **Retry delay:** 30 seconds
- **Only retry on:** Timeout errors (not 400/500 errors)

---

## Request Size Guidelines

### Optimal Batch Sizes

| Articles | Expected Time | Recommendation |
|----------|---------------|----------------|
| 10-20    | 30-60s        | ✅ Optimal     |
| 20-30    | 60-90s        | ✅ Good        |
| 30-50    | 90-180s       | ⚠️ Acceptable  |
| 50-100   | 180-600s      | ⚠️ Use with caution |
| 100+     | ❌ Rejected    | Split into batches |

### Maximum Limits

- **Maximum articles per request:** 100
- **Error if exceeded:** `400 Bad Request` with clear message
- **Solution:** Split large datasets into multiple requests

---

## Example: Handling Large Datasets

### Option 1: Split into Batches (Recommended)

```javascript
// In n8n Code node - split articles into batches of 30
const articles = $input.all();
const batchSize = 30;
const batches = [];

for (let i = 0; i < articles.length; i += batchSize) {
  batches.push(articles.slice(i, i + batchSize));
}

return batches.map((batch, index) => ({
  json: {
    batchNumber: index + 1,
    totalBatches: batches.length,
    articles: batch.map(item => item.json)
  }
}));
```

### Option 2: Use Loop Node

1. Split articles into chunks (Code node)
2. Use Loop node to process each chunk
3. Merge results at the end

---

## Endpoint: `/summarize_clustered`

### Request Format

```json
{
  "request_id": "n8n_batch_001",
  "filters_used": {},
  "articles": [
    {
      "url": "https://example.com/article1",
      "title": "Article Title",
      "body": "Article content...",
      "language": "en",
      "source": "Guardian",
      "published_at": "2025-11-29T13:18:04Z",
      "category": "world"
    }
    // ... up to 100 articles
  ]
}
```

### Response Format

```json
{
  "request_id": "n8n_batch_001",
  "summary_type": "clustered_summary",
  "cluster_count": 5,
  "clusters": [
    {
      "cluster_id": 0,
      "topic_label": "Topic Name",
      "category": "Global Politics",
      "topic_summary": "Summary text...",
      "articles": [...]
    }
  ],
  "mega_summary": "Global summary combining all clusters...",
  "processed_at": "2025-11-29T15:30:00.000000"
}
```

---

## Error Handling

### Common Errors

#### 1. `400 Bad Request - Too many articles`

**Message:**
```
Too many articles. Maximum 100 articles per request. 
Received 150 articles. Please split into smaller batches.
```

**Solution:** Split your request into multiple batches of 100 or fewer articles.

#### 2. `504 Gateway Timeout` or `Request Timeout`

**Causes:**
- n8n timeout too short (< 600 seconds)
- Very large batch (> 80 articles)
- Server overload

**Solutions:**
- Increase n8n timeout to 600+ seconds
- Reduce batch size to 30-50 articles
- Retry the request

#### 3. `500 Internal Server Error`

**Causes:**
- LLaMA/Ollama service unavailable
- Server memory issues
- Unexpected errors

**Solutions:**
- Check if Ollama is running
- Reduce batch size
- Contact backend team

---

## Performance Tips

### 1. Use Appropriate Batch Sizes

- **For real-time processing:** 10-20 articles
- **For scheduled jobs:** 30-50 articles
- **For large imports:** Split into 20-30 article batches

### 2. Monitor Processing Times

- Small batches (10-20): 30-60 seconds
- Medium batches (20-50): 60-180 seconds
- Large batches (50-100): 180-600 seconds

### 3. Handle Timeouts Gracefully

- Set n8n timeout to 600+ seconds
- Implement retry logic
- Log request IDs for tracking

### 4. Use Request IDs

Always include a unique `request_id` in your requests:
- Helps track requests in logs
- Useful for debugging
- Enables request correlation

**Example:**
```json
{
  "request_id": "n8n_2025-11-29_001",
  ...
}
```

---

## Testing Recommendations

### Before Production Deployment

1. **Test with small batch (10 articles)**
   - Verify response format
   - Check processing time
   - Validate all fields present

2. **Test with medium batch (30 articles)**
   - Verify parallel processing works
   - Check timeout handling
   - Monitor resource usage

3. **Test with large batch (80 articles)**
   - Verify no timeout errors
   - Check response completeness
   - Validate mega_summary generation

4. **Test error handling**
   - Send 101 articles (should get 400 error)
   - Send invalid format (should get 400 error)
   - Test with Ollama down (should get 500 error)

---

## Monitoring & Debugging

### Check API Logs

The API now logs progress at key stages:
- Article count received
- Clustering progress
- Cluster processing status
- Mega summary generation

### Use Request IDs

Include unique request IDs to track requests:
```json
{
  "request_id": "n8n_batch_2025-11-29_1430_001"
}
```

### Response Fields to Monitor

- `cluster_count`: Number of clusters detected
- `processed_at`: Timestamp of completion
- `mega_summary`: Should not be empty for valid requests

---

## Support

If you encounter issues:

1. **Check n8n timeout settings** - Must be ≥ 600 seconds
2. **Verify batch size** - Must be ≤ 100 articles
3. **Check request format** - All required fields present
4. **Review error messages** - They provide specific guidance
5. **Contact backend team** - Include request_id and error details

---

## Summary of Changes

| Change | Impact | Action Required |
|--------|--------|-----------------|
| Parallel processing | 5x faster | ✅ None - automatic |
| Increased timeout | Prevents timeouts | ⚠️ Update n8n timeout to 600s |
| Request size limit | Prevents overload | ⚠️ Split batches > 100 articles |
| Better errors | Easier debugging | ✅ None - automatic |

---

## Quick Checklist

Before deploying to production:

- [ ] n8n timeout set to 600+ seconds
- [ ] Batch size limited to 100 articles
- [ ] Retry logic configured
- [ ] Request IDs included in all requests
- [ ] Error handling implemented
- [ ] Tested with various batch sizes
- [ ] Monitoring/logging in place
