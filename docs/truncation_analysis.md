# Article Truncation Analysis

## Summary
Article truncation is **intentional LLM behavior**, not a bug. It's a safeguard to prevent context window overflow.

## Findings

### Where Truncation Occurs

1. **LLaMA Summarizer** (`src/llm_engine/summarizer_llama.py`)
   - **Location**: `summarize_cluster_with_llama()` function (lines 304-314)
   - **Trigger**: When cluster text exceeds LLaMA context window
   - **Action**: Truncates to ~60% of context window to leave room for prompt + response
   - **Method**: Word-based truncation (splits on spaces, takes first N words)

2. **BART Summarizer** (`src/llm_engine/summarizer_bart.py`)
   - **Location**: `summarize_text()` function (lines 117-128)
   - **Trigger**: When input exceeds 900 tokens (BART limit is 1024)
   - **Action**: Token-level truncation before model call
   - **Method**: Encodes text, truncates token IDs, decodes back

### Why Truncation Happens

1. **Context Window Limits**:
   - LLaMA models have fixed context windows (e.g., 4096, 8192 tokens)
   - When multiple articles are combined into cluster text, they can exceed this limit
   - Example: 10 articles × 500 words each = 5000 words ≈ 6500+ tokens

2. **Safety Mechanism**:
   - Truncation prevents model crashes/errors
   - Preserves prompt structure and response space
   - Uses conservative thresholds (60-80% of context) to account for prompt overhead

### Code Evidence

```python
# From summarizer_llama.py line 304-314
if approx_tokens > ctx_tokens:
    print(f"[SUMMARIZER] Warning: Cluster input text is {approx_tokens:,} tokens (>{ctx_tokens:,}), truncating to fit context window")
    # Truncate to ~60% of context window to leave room for prompt and response
    max_input_words = int(ctx_tokens * 0.6 / 1.3)
    words = text.split()
    if len(words) > max_input_words:
        text = " ".join(words[:max_input_words])
```

### Impact

**Pros:**
- Prevents model failures
- Allows processing of large clusters
- System remains stable

**Cons:**
- Information loss for truncated articles
- Later articles in cluster may be cut off
- Summary quality may degrade if important content is truncated

## Recommendations

### Option 1: Pre-summarize Articles (RECOMMENDED)
**Before clustering, summarize each article individually:**
- Reduces cluster text size significantly
- Preserves key information from all articles
- Better summary quality (no truncation needed)

**Implementation:**
1. Add article-level summarization step before clustering
2. Cluster article summaries instead of full texts
3. Use summaries for cluster-level summarization

**Trade-offs:**
- ✅ Better information preservation
- ✅ No truncation needed
- ✅ Higher quality summaries
- ❌ Additional LLM calls (cost/time)
- ❌ Requires pipeline restructuring

### Option 2: Hierarchical Summarization (Current Approach)
**Already implemented but could be improved:**
- Current: Truncates then uses hierarchical summarization
- Improvement: Use hierarchical summarization BEFORE truncation becomes necessary

**Implementation:**
- Detect large clusters early
- Apply hierarchical summarization proactively
- Only truncate as last resort

### Option 3: Smart Article Selection
**Limit articles per cluster:**
- Use top-N most representative articles per cluster
- Skip less relevant articles
- Reduces text size without truncation

**Implementation:**
- Use cluster membership probabilities (HDBSCAN provides this)
- Select top articles by probability
- Summarize only selected articles

## Conclusion

**Truncation is expected behavior**, but **article summarization before clustering would be better** because:
1. Preserves information from all articles
2. Reduces cluster text size naturally
3. Improves summary quality
4. Aligns with incremental clustering goals (summaries can be matched to existing clusters)

This aligns with the proposed incremental clustering approach (Option 2 from architecture notes).
