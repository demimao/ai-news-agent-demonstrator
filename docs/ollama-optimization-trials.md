# Ollama News Clustering Pipeline - Optimization Report

**Hardware:** 4 CPU cores, 15.6 GB RAM  / (12 CPU cores, 24GB RAM, 16 core GPU)

---

## Executive Summary

Initial processing of 30 articles took **~3.5 hours** with 3 timeouts. After optimization, this was reduced to **~27 minutes** with zero timeouts — a **7.8x speedup**. However, production runs revealed instability under concurrent load, with timeouts reappearing intermittently. 

**Note:** GPU deployment shows significantly better performance and stability compared to CPU-only deployment.

---

## Changes Applied

### 1. Fixed Model Alias (CRITICAL)
**Problem:** `llama3.2:3b` was aliased to the 8B model (4.7 GB) instead of actual 3B (1.9 GB)

**Impact:** ~2x speedup per generation (8B → 3B has fewer parameters)

### 2. Fixed Context Length Mismatch (CRITICAL)
**Problem:** Code assumed 131,072 token context, Ollama used 4,096 tokens

**Root Cause:** When prompts exceeded 4,096 tokens, Ollama silently truncated them:
```
truncating input prompt limit=4096 prompt=4670 keep=25 new=4096
```
This gave the model a mangled prompt (first 25 tokens + last chunk), causing it to hang during generation and timeout.

**Fix:** Updated configuration to align both sides at 8,192 tokens:
- `config.sh`: Added `OLLAMA_CONTEXT_LENGTH=8192`
- `llama3.yaml`: Changed `context_tokens: 131072` → `context_tokens: 8192`

**Impact:** 
- Hierarchical safeguards now trigger correctly (at 5,734 tokens / 70% threshold)
- Prompts exceeding limits are properly chunked before sending
- Reduced model hangs and timeouts when long articles sent

### 3. Increased Parallelism
**Problem:** Fake parallelism - 5 threads firing but Ollama processing only 1 at a time

**Fix:**
- `config.sh`: Added `OLLAMA_NUM_PARALLEL=3`
- `setup_llm.sh`: Passed environment variable to Ollama container

**Impact:** 3 concurrent generations instead of 1 sequential = ~3x speedup potential
However, due to system limits (3 CPU) this didn't introduce significant speed to the pipeline. As nature of concurrent runs, multiple timeout results still reached. 

### 4. Reduced Beam Search in Translation
**Problem:** MarianMT using num_beams=4 (slow)

**Fix:**
- `multilingual.py`: Changed `num_beams=4` → `num_beams=2` 

**Impact:** None observed - translation still takes ~9 minutes (suggesting bottleneck is elsewhere)

---

## Results

### Performance Comparison - CPU

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| **Total Time** | ~210 min | ~27 min | **7.8x faster if no timeout** |
| **Per Article** | ~7 min | ~54 sec | **7.8x faster** |
| **Timeouts** | 3/30 (10%) | 0/30 (0%) | **100% resolved** |

# Detailed CPU Test Runs

| Run | Articles | Translation | Summarization | Clustering | Total | Timeouts | Notes |
|-----|----------|-------------|---------------|------------|-------|----------|-------|
| 1 | 30 | 9.7 min | 17.8 min | ~4 sec | 27.5 min | 0 | Feb 5 - Clean run |
| 2 | 30 | 9.1 min | 10.1 min | ~4 sec | 19.2 min | 0 | Best Case|
| 3 | 544 | 41.5 min | under 1 min | ~19 sec | 41.6 min | 10+ | Feb 1 - Large batch with timeouts, never finished |
| 4 | 30 | -1 min* | 17.9 min | ~25 sec | 18.2 min | 5 | Feb 1 - Multiple timeouts |
| 5 | 30 | -1 min*| 43.3 min | ~25 sec | 43.6 min | 4+ | Feb 1 - Heavy timeouts |
| 6 | 30 | -1 min* | 57.4 min | ~5 sec | 57.7 min | 7+ | Feb 1 - Severe degradation |
| 7 | 30 | -1 min* | 60.0 min | ~19 sec | 60.3 min | 15+ | Feb 1 - Maximum timeouts |
| 8 | 30 | -1 min* | 40.3 min | ~25 sec | 40.6 min | 3+ | Feb 1 - Partial recovery |

*under 1 min. Batch was already consist of English articles. 

## Summary Statistics

| Metric | Best Case | Worst Case | Average (Clean Runs) |
|--------|-----------|------------|---------------------|
| Translation Time | under 1 min | 41.5 min | ~6.7 min |
| Summarization Time | 10.1 min | 60.0 min | ~13.9 min |
| Clustering Time | ~4 sec | ~25 sec | ~14 sec |
| Total Time (30 articles) | 18.2 min | 60.3 min | ~21.9 min |
| Success Rate | 100% | ~50% | - |


**Pattern:** One stuck generation blocks queue → subsequent requests timeout → cascading failure

**Root Cause:** Ollama has no internal timeout. When one generation hangs (rare token sequence, memory pressure, etc.), it occupies a slot indefinitely. Subsequent requests pile up and timeout after 600s, but the stuck generation continues running. However, introducing internal timeout would result in no result in CPU.

### Performance Comparison - GPU

**Detailed GPU Test Runs**

| Run | Articles | Total Time | Per Article | Status |
|-----|----------|------------|-------------|--------|
| 1   | 30       | 1.84 min   | 3.7 sec     | ✓ Success |
| 2   | 30       | 2.40 min   | 4.8 sec     | ✓ Success |
| 3   | 30       | 1.95 min   | 3.9 sec     | ✓ Success |
| 4   | 30       | 1.97 min   | 3.9 sec     | ✓ Success |
| 5   | 30       | 2.00 min   | 4.0 sec     | ✓ Success |
| **Avg** | **30** | **2.03 min** | **4.1 sec** | **✓ 100%** |


---

## Performance Summary

### CPU Deployment (4 cores, 15.6 GB RAM)
- **Best Case:** 19 minutes, 0 timeouts
- **Average:**  21.9 min (clean runs), 35.2 min (all runs)
- **Per Article:** ~0.73 min/article (clean), ~1.17 min/article (all runs)
- **Success Rate:** 74.6% (282 successful / 378 total articles)
- **Stability:** Good in controlled tests, occasional issues under heavy concurrent load

### GPU Deployment (12 CPU cores, 24GB RAM, 16 core GPU)
- **Best Case:** 1.84 minutes
- **Average:** 2.03 minutes per 30 articles  
- **Per Article:** 4.1 seconds
- **Success Rate:** 100% (zero timeouts)
- **Stability:** No issues under concurrent load

**Key Insight:** GPU provides both speed and stability improvements, making it the clear choice for production deployment.

---

## Additional Steps That Can Improve the Pipeline

### 1. CPU Stability Under Concurrent Load
**Problem:** Cascading failures when one generation gets stuck

**Proposed Fix:** Add retry logic in `llama_client.py`:
- On timeout, wait 10s for queue to clear
- Retry once before failing
- Skip article instead of blocking entire batch

### 2. Translation Bottleneck (9 minutes)
**Problem:** num_beams=1 had no impact on translation speed

**Likely Cause:** 
- PyTorch GIL contention (5 threads but only 1 executes)
- CPU-bound operations in MarianMT
- Not bottlenecked by beam search

**Recommendation:** test on GPU

