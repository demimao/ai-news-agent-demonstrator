# Performance Optimization Guide for n8n Processing

## Why Processing Takes Long Time

### Current Pipeline Flow (n8n endpoints)

**For `/cluster_articles_n8n` and `/cluster_incremental_n8n`:**

1. **Translation** (Sequential) - ~100-200ms per article
   - Each article translated individually
   - MarianMT model loading overhead
   - No caching

2. **Summarization** (Parallel, 5 workers) - ~2-5 seconds per article
   - LLaMA/Ollama calls are slow
   - Currently parallelized with 5 workers
   - Each article summarized individually

3. **Embedding Generation** (Sequential) - ~50-100ms per article
   - SBERT model processes articles one by one
   - No batching optimization

4. **Clustering** (HDBSCAN/KMeans) - ~100-500ms total
   - Depends on number of articles
   - Generally fast

**Total Time Estimate:**
- 10 articles: ~25-50 seconds
- 50 articles: ~125-250 seconds (2-4 minutes)
- 100 articles: ~250-500 seconds (4-8 minutes)

---

## Optimization Steps & Improvements

### ✅ OPTIMIZATION 1: Parallel Translation (HIGH IMPACT)

**Current:** Sequential translation, one article at a time  
**Location:** `src/api/endpoints/cluster_articles_n8n.py` (lines 128-143)  
**Location:** `src/api/endpoints/cluster_incremental_n8n.py` (lines 325-346)

**Change:**
```python
# BEFORE (Sequential)
for art in payload.articles:
    translated = translate_single_article(art_dict)  # ~100-200ms each

# AFTER (Parallel)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=5) as executor:
    translated_articles = list(executor.map(translate_single_article, article_dicts))
```

**Time Improvement:**
- 10 articles: 1000-2000ms → 200-400ms (**5x faster**)
- 50 articles: 5000-10000ms → 1000-2000ms (**5x faster**)

**Code Location:**
- `src/api/endpoints/cluster_articles_n8n.py:128-143`
- `src/api/endpoints/cluster_incremental_n8n.py:325-346`
- `src/llm_engine/multilingual.py:197-236` (translate_single_article function)

---

### ✅ OPTIMIZATION 2: Batch Embedding Generation (MEDIUM IMPACT)

**Current:** Sequential embedding generation  
**Location:** `src/api/endpoints/cluster_articles_n8n.py` (line 227)  
**Location:** `src/api/endpoints/cluster_incremental_n8n.py` (lines 417-428)

**Change:**
```python
# BEFORE (One at a time)
embeddings = []
for text in texts:
    embedding = encode([text])  # Single call per text

# AFTER (Batch)
embeddings = encode(texts_list)  # Single batch call
```

**Note:** The `encode()` function already supports batching, but we need to ensure we're passing all texts at once.

**Time Improvement:**
- 10 articles: 500-1000ms → 100-200ms (**5x faster**)
- 50 articles: 2500-5000ms → 500-1000ms (**5x faster**)

**Code Location:**
- `src/api/endpoints/cluster_articles_n8n.py:227` (already batched, verify)
- `src/api/endpoints/cluster_incremental_n8n.py:417-428` (already batched, verify)
- `src/clustering/embeddings.py` (encode function)

---

### ✅ OPTIMIZATION 3: Increase Parallel Workers for Summarization (MEDIUM IMPACT)

**Current:** 5 parallel workers for summarization  
**Location:** `src/api/endpoints/cluster_incremental_n8n.py` (line 372)  
**Location:** `src/api/endpoints/cluster_articles_n8n.py` (line 165 - not parallelized!)

**Change:**
```python
# BEFORE
max_workers=5

# AFTER (if CPU/memory allows)
max_workers=10  # or based on CPU count
```

**Important:** `cluster_articles_n8n.py` is NOT using parallel execution! It calls `summarize_articles_batch` synchronously.

**Time Improvement:**
- 10 articles: 20-50s → 10-25s (**2x faster**)
- 50 articles: 100-250s → 50-125s (**2x faster**)

**Code Location:**
- `src/api/endpoints/cluster_articles_n8n.py:165` - **NEEDS FIX** (not parallelized)
- `src/api/endpoints/cluster_incremental_n8n.py:372` (already parallelized)
- `src/llm_engine/summarizer_llama.py:379-384` (summarize_articles_batch function)

---

### ✅ OPTIMIZATION 4: Skip Translation for English Articles (LOW-MEDIUM IMPACT)

**Current:** Translation check happens but still has overhead  
**Location:** `src/llm_engine/multilingual.py:197-236`

**Change:**
```python
# BEFORE (in endpoint)
translated = translate_single_article(art_dict)  # Always called

# AFTER (early exit)
if art_dict.get("language", "en").lower() == "en":
    translated = art_dict  # Skip translation entirely
else:
    translated = translate_single_article(art_dict)
```

**Time Improvement:**
- If 50% English articles: ~500-1000ms saved per batch
- If 80% English articles: ~800-1600ms saved per batch

**Code Location:**
- `src/api/endpoints/cluster_articles_n8n.py:132-143`
- `src/api/endpoints/cluster_incremental_n8n.py:329-346`

---

### ✅ OPTIMIZATION 5: Add Translation Caching (HIGH IMPACT - FUTURE)

**Current:** No caching, same articles translated repeatedly  
**Location:** New feature needed

**Implementation:**
```python
from functools import lru_cache
from hashlib import md5

_translation_cache = {}

def translate_single_article_cached(article: Dict[str, Any]) -> Dict[str, Any]:
    """Translation with caching based on article content hash."""
    # Create cache key from content
    cache_key = md5(f"{article.get('title', '')}{article.get('body', '')}".encode()).hexdigest()
    
    if cache_key in _translation_cache:
        return _translation_cache[cache_key]
    
    translated = translate_single_article(article)
    _translation_cache[cache_key] = translated
    return translated
```

**Time Improvement:**
- Repeated articles: 100-200ms → 0ms (**instant**)
- Useful for reprocessing same articles

**Code Location:**
- New: `src/llm_engine/multilingual.py` (add caching wrapper)

---

### ✅ OPTIMIZATION 6: Optimize Summarization Target Words (LOW IMPACT)

**Current:** 100 words per article summary  
**Location:** `src/api/endpoints/cluster_incremental_n8n.py` (line 377)

**Change:**
```python
# BEFORE
target_words_per_article=100

# AFTER (for clustering only, summaries can be shorter)
target_words_per_article=50  # Shorter summaries = faster processing
```

**Time Improvement:**
- ~20-30% faster summarization
- Trade-off: Less detailed summaries (but sufficient for clustering)

**Code Location:**
- `src/api/endpoints/cluster_incremental_n8n.py:377`
- `src/api/endpoints/cluster_articles_n8n.py:165` (no target_words specified, uses default)

---

## Summary of Optimizations

| Optimization | Impact | Time Saved (10 articles) | Time Saved (50 articles) | Status |
|-------------|--------|-------------------------|-------------------------|--------|
| 1. Parallel Translation | HIGH | 800-1600ms | 4000-8000ms | ❌ Not implemented |
| 2. Batch Embeddings | MEDIUM | 400-800ms | 2000-4000ms | ✅ Already implemented |
| 3. Increase Workers | MEDIUM | 10-25s | 50-125s | ⚠️ Partial (cluster_articles_n8n not parallel) |
| 4. Skip EN Translation | LOW-MEDIUM | 500-1000ms | 500-1000ms | ❌ Not implemented |
| 5. Translation Cache | HIGH | Variable | Variable | ❌ Not implemented |
| 6. Shorter Summaries | LOW | 5-10s | 25-50s | ❌ Not implemented |

---

## Expected Overall Improvement

**Before Optimizations:**
- 10 articles: ~25-50 seconds
- 50 articles: ~125-250 seconds (2-4 minutes)

**After All Optimizations:**
- 10 articles: ~8-15 seconds (**3-5x faster**)
- 50 articles: ~40-80 seconds (**3-5x faster**)

---

## Additional Suggestions

### 1. **Async/Await Pattern**
Convert endpoints to fully async to handle multiple requests concurrently:
- Location: `src/api/endpoints/cluster_articles_n8n.py` (currently sync)
- Benefit: Better resource utilization

### 2. **Streaming Responses**
For large batches, stream partial results back to n8n:
- Benefit: n8n can start processing clusters as they're ready
- Reduces perceived latency

### 3. **Database Caching**
Store translations and summaries in database (OpenSearch/PostgreSQL):
- Benefit: Avoid reprocessing same articles
- Location: Integration with n8n/OpenSearch

### 4. **Model Warmup**
Pre-load models (MarianMT, SBERT, LLaMA) at startup:
- Benefit: Eliminates first-request cold start
- Location: `src/api/main.py` (startup event)

### 5. **Request Batching**
n8n should batch articles (e.g., 20-50 per request) instead of sending one by one:
- Benefit: Better parallelization
- Trade-off: Larger payloads

### 6. **Monitoring & Metrics**
Add timing metrics to identify bottlenecks:
- Location: Add to all endpoints
- Benefit: Data-driven optimization

---

## Priority Implementation Order

1. **CRITICAL:** Fix `cluster_articles_n8n.py` to use parallel summarization (Optimization 3)
2. **HIGH:** Implement parallel translation (Optimization 1)
3. **MEDIUM:** Skip translation for English articles (Optimization 4)
4. **MEDIUM:** Reduce summary target words for clustering (Optimization 6)
5. **FUTURE:** Add translation caching (Optimization 5)

---

## Code Locations Summary

| Component | File | Lines |
|-----------|------|-------|
| Translation (sequential) | `src/api/endpoints/cluster_articles_n8n.py` | 128-143 |
| Translation (sequential) | `src/api/endpoints/cluster_incremental_n8n.py` | 325-346 |
| Translation function | `src/llm_engine/multilingual.py` | 197-236 |
| Summarization (parallel) | `src/api/endpoints/cluster_incremental_n8n.py` | 370-380 |
| Summarization (NOT parallel!) | `src/api/endpoints/cluster_articles_n8n.py` | 165 |
| Summarization function | `src/llm_engine/summarizer_llama.py` | 379-384 |
| Embedding generation | `src/api/endpoints/cluster_articles_n8n.py` | 227 |
| Embedding generation | `src/api/endpoints/cluster_incremental_n8n.py` | 417-428 |
| Embedding function | `src/clustering/embeddings.py` | encode() |
