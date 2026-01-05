# Performance Optimizations for Large Data Batches

## Current Performance Issues

The n8n team is experiencing timeouts with large data batches. Here are the identified bottlenecks and solutions:

### Bottlenecks Identified:

1. **Sequential LLaMA Calls** (Biggest Issue)
   - Each cluster requires 3-4 sequential LLaMA API calls:
     - Cluster summary generation
     - Topic label generation
     - Category label generation
   - For 10 clusters = 30-40 sequential API calls
   - Each call takes 5-15 seconds = 150-600 seconds total

2. **No Async/Parallel Processing**
   - All LLaMA calls are synchronous and blocking
   - Clusters are processed one at a time

3. **Timeout Too Short**
   - LLaMA client timeout: 300 seconds (5 minutes)
   - FastAPI has no explicit timeout configuration
   - n8n may timeout before the API finishes

4. **No Request Size Limits**
   - Very large article batches can cause memory issues
   - No chunking or batching strategy

---

## Optimization Solutions

### Solution 1: Add Async/Parallel Processing (HIGHEST PRIORITY)

**Impact:** 3-5x speedup for multi-cluster requests

Convert the endpoint to use async/parallel processing for cluster summaries:

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any

# Process clusters in parallel
async def process_cluster_async(cluster_data: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single cluster asynchronously."""
    # Run blocking LLaMA calls in thread pool
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        # Parallel execution of LLaMA calls
        summary_task = loop.run_in_executor(
            executor, 
            summarize_cluster_with_llama,
            cluster_data["combined_text"],
            "en"
        )
        # ... other tasks
```

### Solution 2: Increase Timeouts

**Files to modify:**
- `src/llm_engine/llama_client.py`: Increase default timeout
- `src/api/main.py`: Add FastAPI timeout middleware
- `uvicorn` startup: Increase timeout settings

### Solution 3: Add Request Size Limits & Chunking

For very large batches (>50 articles), implement chunking:
- Process articles in batches of 20-30
- Return partial results if needed
- Add pagination support

### Solution 4: Optimize Embedding Generation

The embedding generation already uses batch_size=32, but we can:
- Pre-cache embeddings for common articles
- Use GPU acceleration if available
- Optimize chunking parameters

---

## Implementation Plan

### Phase 1: Quick Wins (Immediate)

1. **Increase Timeouts**
   - LLaMA client: 300s → 600s (10 minutes)
   - FastAPI: Add timeout middleware
   - uvicorn: Increase timeout

2. **Add Progress Logging**
   - Log progress for long-running requests
   - Help n8n team understand processing status

### Phase 2: Parallel Processing (High Impact)

1. **Convert to Async Endpoints**
   - Use FastAPI async support
   - Process clusters in parallel
   - Use ThreadPoolExecutor for blocking LLaMA calls

2. **Batch LLaMA Calls**
   - Group multiple small calls when possible
   - Reduce API round-trips

### Phase 3: Advanced Optimizations

1. **Request Chunking**
   - Split large requests into smaller batches
   - Process in parallel
   - Merge results

2. **Caching**
   - Cache embeddings for identical articles
   - Cache cluster summaries for similar clusters

---

## Recommended Immediate Actions

1. **Increase timeouts** (5 minutes)
2. **Add async processing** (1-2 days)
3. **Add request size validation** (30 minutes)
4. **Add progress logging** (1 hour)

---

## Expected Performance Improvements

| Optimization | Current Time | Optimized Time | Improvement |
|-------------|--------------|----------------|-------------|
| 10 clusters (sequential) | 300-600s | 60-120s | 5x faster |
| 20 clusters (sequential) | 600-1200s | 120-240s | 5x faster |
| 50+ articles | Timeout | 300-600s | Prevents timeout |

---

## Testing Recommendations

1. Test with 10, 20, 50, 100 articles
2. Monitor memory usage
3. Test timeout scenarios
4. Verify n8n integration works with longer timeouts
