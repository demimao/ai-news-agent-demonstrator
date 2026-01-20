# Endpoints That Need Translation Updates

## Endpoints That Receive Articles (Need Translation)

### ✅ **Must Update** - These endpoints receive articles and process them:

#### 1. `/cluster_summary` ⭐ **HIGH PRIORITY**
- **File**: `src/api/endpoints/cluster_summary.py`
- **Why**: Receives articles, summarizes them, clusters them
- **Change**: Translate articles before summarization (line ~354)
- **Impact**: Core clustering endpoint

#### 2. `/summarize_clustered` ⭐ **HIGH PRIORITY**
- **File**: `src/api/endpoints/summarize_clustered.py`
- **Why**: Receives articles, summarizes them, clusters them
- **Change**: Translate articles before summarization (line ~271)
- **Impact**: Core clustering endpoint

#### 3. `/cluster_incremental` ⭐ **HIGH PRIORITY**
- **File**: `src/api/endpoints/cluster_incremental.py`
- **Why**: Receives articles, matches to existing clusters or creates new ones
- **Change**: Translate articles before summarization (line ~144)
- **Impact**: Incremental clustering endpoint

#### 4. `/summarize_batch` ⚠️ **MEDIUM PRIORITY**
- **File**: `src/api/endpoints/summarize_batch.py`
- **Why**: Receives articles, concatenates and summarizes them
- **Change**: Translate articles before concatenation (line ~105)
- **Impact**: Batch summarization (no clustering)

#### 5. `/summarize_with_style` ⚠️ **MEDIUM PRIORITY**
- **File**: `src/api/endpoints/summarize_with_style.py`
- **Why**: Receives articles, summarizes and rewrites with different styles
- **Change**: Translate articles before summarization (line ~142)
- **Impact**: Style-based summarization

#### 6. `/keywords` ⚠️ **MEDIUM PRIORITY**
- **File**: `src/api/endpoints/keywords.py`
- **Why**: Receives articles, extracts LDA/TF-IDF keywords
- **Change**: Translate articles before keyword extraction (line ~132)
- **Impact**: Keyword extraction (uses English preprocessing)

---

### ❌ **No Changes Needed** - These endpoints don't receive articles:

#### 7. `/topic_label`
- **File**: `src/api/endpoints/topic_label.py`
- **Why**: Receives `summary` (already processed), not articles
- **Change**: None needed (summary is already in English)

#### 8. `/category_label`
- **File**: `src/api/endpoints/category_label.py`
- **Why**: Receives `summary` (already processed), not articles
- **Change**: None needed (summary is already in English)

#### 9. `/cluster_stats`
- **File**: `src/api/endpoints/cluster_stats.py`
- **Why**: Reads from cluster storage, doesn't process articles
- **Change**: None needed

#### 10. `/cluster_maintenance`
- **File**: `src/api/endpoints/cluster_maintenance.py`
- **Why**: Operates on existing clusters, doesn't process articles
- **Change**: None needed

---

## Core Pipeline Functions That Need Updates

### ✅ **Must Update** - These functions process articles:

#### 1. `cluster_articles()` ⭐ **HIGH PRIORITY**
- **File**: `src/clustering/cluster_pipeline.py`
- **Why**: Currently filters out non-English articles (line ~70)
- **Change**: Remove language filter, add translation before clustering
- **Impact**: Core clustering function

#### 2. `cluster_articles_incremental()` ⭐ **HIGH PRIORITY**
- **File**: `src/clustering/cluster_pipeline.py`
- **Why**: Processes articles for incremental clustering
- **Change**: Add translation before processing (line ~262)
- **Impact**: Incremental clustering function

---

## Summary Table

| Endpoint | Priority | Receives Articles? | Needs Translation? | File |
|----------|----------|-------------------|-------------------|------|
| `/cluster_summary` | ⭐ High | ✅ Yes | ✅ Yes | `cluster_summary.py` |
| `/summarize_clustered` | ⭐ High | ✅ Yes | ✅ Yes | `summarize_clustered.py` |
| `/cluster_incremental` | ⭐ High | ✅ Yes | ✅ Yes | `cluster_incremental.py` |
| `/summarize_batch` | ⚠️ Medium | ✅ Yes | ✅ Yes | `summarize_batch.py` |
| `/summarize_with_style` | ⚠️ Medium | ✅ Yes | ✅ Yes | `summarize_with_style.py` |
| `/keywords` | ⚠️ Medium | ✅ Yes | ✅ Yes | `keywords.py` |
| `/topic_label` | ❌ None | ❌ No (receives summary) | ❌ No | `topic_label.py` |
| `/category_label` | ❌ None | ❌ No (receives summary) | ❌ No | `category_label.py` |
| `/cluster_stats` | ❌ None | ❌ No | ❌ No | `cluster_stats.py` |
| `/cluster_maintenance` | ❌ None | ❌ No | ❌ No | `cluster_maintenance.py` |

---

## Implementation Pattern

### Standard Pattern for Each Endpoint:

```python
from llm_engine.multilingual import translate_article

# At the start of endpoint function:
translated_articles = []
for art in payload.articles:
    if art.language != "en":
        # Translate to English
        translated = translate_article(art.dict(), target_language="en")
        translated_articles.append(translated)
    else:
        translated_articles.append(art)

# Use translated_articles instead of payload.articles for processing
```

---

## Request & Response Format Changes

### Request Formats: **NO CHANGES** ✅

**Clients continue to send the same format:**
- Articles still have `language` field (e.g., `"language": "de"` or `"language": "en"`)
- No new required fields
- Backward compatible

**Example Request (unchanged):**
```json
{
  "request_id": "req_123",
  "articles": [
    {
      "id": "article_1",
      "title": "German Article Title",
      "body": "German article body...",
      "language": "de",  // ← Client sends this (unchanged)
      "source": "Reuters"
    }
  ]
}
```

### Response Formats: **YES CHANGES** ⚠️

**Articles in responses will have new optional field:**

#### Updated Article Schema:
```python
# src/api/schemas.py
class Article(BaseModel):
    id: str
    title: str
    body: str
    language: str  # ← Will be "en" after translation
    original_language: Optional[str] = None  # ← NEW: Preserved from original
    source: Optional[str] = None
    published_at: Optional[str] = None
```

#### Response Examples:

**Before Translation (current):**
```json
{
  "clusters": [
    {
      "articles": [
        {
          "id": "article_1",
          "title": "German Title",
          "body": "German body...",
          "language": "de"  // ← Original language
        }
      ]
    }
  ]
}
```

**After Translation (new):**
```json
{
  "clusters": [
    {
      "articles": [
        {
          "id": "article_1",
          "title": "English Title",  // ← Translated
          "body": "English body...",  // ← Translated
          "language": "en",           // ← Updated to English
          "original_language": "de"   // ← NEW: Preserved original
        }
      ]
    }
  ]
}
```

---

## Endpoints with Response Format Changes

### Endpoints That Return Articles in Response:

#### 1. `/cluster_summary`
- **Response Model**: `ClusterInfo.articles: List[Article]`
- **Change**: Articles will have `original_language` field added
- **File**: `src/api/endpoints/cluster_summary.py` (line ~85, ~150-154)

#### 2. `/summarize_clustered`
- **Response Model**: `clusters[].articles: List[Article]`
- **Change**: Articles will have `original_language` field added
- **File**: `src/api/endpoints/summarize_clustered.py` (line ~100-120)

#### 3. `/cluster_incremental`
- **Response Model**: Returns `article_ids` only (no Article objects)
- **Change**: None needed (doesn't return Article objects)

#### 4. `/summarize_batch`
- **Response Model**: Returns `article_ids` only (no Article objects)
- **Change**: None needed (doesn't return Article objects)

#### 5. `/summarize_with_style`
- **Response Model**: Returns `article_ids` only (no Article objects)
- **Change**: None needed (doesn't return Article objects)

#### 6. `/keywords`
- **Response Model**: Returns `article_ids` only (no Article objects)
- **Change**: None needed (doesn't return Article objects)

---

## Schema Changes Required

### 1. Update Article Model (Required)

**File**: `src/api/schemas.py`

**Change**:
```python
class Article(BaseModel):
    """Article model used across multiple endpoints."""
    id: str
    title: str
    body: str
    language: str
    original_language: Optional[str] = None  # ← ADD THIS
    source: Optional[str] = None
    published_at: Optional[str] = None
```

**Why**: 
- Optional field (backward compatible)
- Clients don't need to send it
- Backend populates it after translation

### 2. Update Response Construction (Required)

**Where**: Endpoints that return Article objects need to preserve `original_language`

**Pattern**:
```python
# After translation, when creating Article objects for response:
articles_for_response = []
for art in translated_articles:
    article_obj = Article(
        id=art["id"],
        title=art["title"],  # Translated
        body=art["body"],    # Translated
        language="en",       # Updated
        original_language=art.get("original_language"),  # Preserved
        source=art.get("source"),
        published_at=art.get("published_at"),
    )
    articles_for_response.append(article_obj)
```

---

## Files to Modify

### Schema Files (1 file):
1. ✅ `src/api/schemas.py` (add `original_language: Optional[str] = None` to Article)

### Endpoint Files (6 files):
2. ✅ `src/api/endpoints/cluster_summary.py` (translate + preserve original_language in responses)
3. ✅ `src/api/endpoints/summarize_clustered.py` (translate + preserve original_language in responses)
4. ✅ `src/api/endpoints/cluster_incremental.py` (translate articles)
5. ✅ `src/api/endpoints/summarize_batch.py` (translate articles)
6. ✅ `src/api/endpoints/summarize_with_style.py` (translate articles)
7. ✅ `src/api/endpoints/keywords.py` (translate articles)

### Pipeline Files (1 file):
8. ✅ `src/clustering/cluster_pipeline.py` (remove language filter, add translation)

### New Files (1 file):
9. ✅ `src/llm_engine/multilingual.py` (create translation module)

---

## Summary

### Request Formats: **NO CHANGES**
- Clients send same format
- `language` field already exists
- Backward compatible

### Response Formats: **YES CHANGES**
- Article model: Add `original_language: Optional[str] = None`
- Endpoints returning Article objects: Preserve `original_language` after translation
- Endpoints returning only `article_ids`: No changes needed

### Total Changes: **1 Schema + 6 Endpoints + 1 Pipeline Function + 1 New Module**
