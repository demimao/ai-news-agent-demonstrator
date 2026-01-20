# Multilingual Translation Strategy

## Research Foundation

This strategy is supported by multiple research papers comparing translation-first approaches vs multilingual embeddings for cross-lingual NLP tasks.

### Key Research Papers

1. **"Cross-lingual Text Clustering in a Large System"** (Schneider, Sankaranarayanan, Samet, 2023)
   - **Finding**: Translating early helps normalize across languages before embedding/clustering, especially for downstream tasks like topic detection and summarization
   - **Source**: Google Research
   - **Relevance**: Real-world news clustering system with 19+ languages

2. **"Revisiting Machine Translation for Cross-lingual Classification"** (Artetxe et al., 2023)
   - **Finding**: For classification tasks, translating input texts early (before embedding) can outperform multilingual embeddings, especially when translation quality is high
   - **Source**: ArXiv:2305.14240
   - **Relevance**: Direct comparison of translate-test vs multilingual models

3. **"Simplifying Multilingual News Clustering Through Projection From a Shared Space"** (Santos, Mendes, Miranda et al., 2022)
   - **Finding**: While multilingual embeddings work, translating into a target language (e.g., English) reduces language-specific artifacts and improves cluster coherence
   - **Source**: ArXiv:2204.13418
   - **Relevance**: Zero-shot news clustering across languages

4. **GDELT Project: "Multilingual Embedding vs Machine Translation + English Embedding"** (2023)
   - **Finding**: Translating to English first, then embedding with English encoder reduces language bias, improves consistency, and simplifies adding new languages
   - **Source**: blog.gdeltproject.org
   - **Relevance**: Practical evaluation on real-world news data including German

5. **"Cross-lingual embedding methods and applications: A systematic review for low-resourced scenarios"** (2025)
   - **Finding**: When resource constraints exist, translation + English-only embeddings often beats multilingual embeddings without enough parallel training data
   - **Source**: ScienceDirect
   - **Relevance**: German is high-resource, but English models are typically better-tuned

### Research Consensus

**Translate-First Advantages** (Supported by Research):
- ✅ Reduces language bias in similarity/clustering tasks
- ✅ Improves cluster coherence across languages
- ✅ Better performance when translation quality is high
- ✅ Simplifies pipeline (one language to handle)
- ✅ Easier to extend to new languages (just add translation)

**For German Specifically**:
- German→English translation quality is high (typologically similar languages)
- English embedding models are more mature and better-tuned
- Translation-first approach is well-supported by research

---

## Current State Analysis

### What We Have
1. **Language Detection**: `langdetect` library (detects language from text)
2. **Article Schema**: Articles have `language` field (e.g., "en", "de")
3. **Translation Placeholder**: `src/llm_engine/multilingual.py` exists but is empty
4. **Hardcoded English**: Most endpoints assume English-only

### Current Limitations
1. **Clustering Filters Out Non-English**:
   ```python
   # cluster_pipeline.py line 70
   filtered_articles = [
       a for a in articles
       if a.get("language", "en") == "en"  # ❌ German articles filtered out
   ]
   ```

2. **English-Only SBERT Model**:
   - Current: `sentence-transformers/all-MiniLM-L6-v2` (English-only)
   - Cannot generate meaningful embeddings for German text

3. **English-Only LDA Preprocessing**:
   ```python
   # lda_pipeline.py line 16
   STOPWORDS = set(stopwords.words("english"))  # ❌ English only
   # Line 26: regex only matches [a-z] - misses German characters
   tokens = re.findall(r"[a-z]{3,}", text)  # ❌ No ä, ö, ü, ß
   ```

4. **Hardcoded English Output**:
   - All summarization endpoints use `language="en"`
   - No translation happens currently

---

## Strategy: Translate Articles Early, Process in English

### Core Principle
**Translate articles to English BEFORE clustering and summarization**, then process everything in English. Keep cluster summaries in English (clusters contain mixed-language articles).

### Why This Approach?

#### ✅ Advantages
1. **Single Language Processing**: All downstream components (LDA, topic labeling, category labeling) work optimally in English
2. **Better Clustering**: English articles and translated German articles cluster together (same topic, different original language)
3. **Consistent Quality**: English LLM prompts produce better results than multilingual prompts
4. **Simpler Implementation**: No need for language-specific preprocessing
5. **Cost Efficient**: Translate once, process many times
6. **Maintainability**: One codebase, not language-specific branches
7. **Mixed Clusters**: German and English articles on same topic cluster together naturally

#### ⚠️ Considerations
1. **Translation Quality**: Need reliable DE→EN translation
2. **Translation Latency**: Adds ~100-200ms per German article (cached after first use)
3. **Information Loss**: Some nuances may be lost in translation (acceptable for news articles)

---

## Implementation Plan

### Phase 1: Translation Infrastructure

#### 1.1 Choose Translation Service

**Option A: MarianMT (Hugging Face)** ✅ Recommended
- **Pros**: Free, offline, fast, good quality for DE↔EN
- **Cons**: Requires model download (~500MB), GPU recommended for speed
- **Model**: `Helsinki-NLP/opus-mt-de-en` (German → English)

**Option B: Google Translate API**
- **Pros**: High quality, supports many languages
- **Cons**: Paid, requires API key, rate limits

**Option C: DeepL API**
- **Pros**: Best quality for German
- **Cons**: Paid, rate limits

**Recommendation**: Start with **MarianMT** (free, good quality), upgrade to DeepL if needed.

#### 1.2 Translation Module

```python
# src/llm_engine/multilingual.py

from transformers import MarianMTModel, MarianTokenizer
from typing import Optional, Dict, Any

# Cache models globally
_de_en_model = None
_de_en_tokenizer = None
_model_lock = Lock()

def translate_de_to_en(text: str) -> str:
    """
    Translate German text to English using MarianMT.
    
    Parameters
    ----------
    text : str
        German text to translate.
    
    Returns
    -------
    str
        English translation.
    """
    global _de_en_model, _de_en_tokenizer
    
    if not text.strip():
        return ""
    
    # Load model if not already loaded (cached)
    if _de_en_model is None:
        with _model_lock:
            if _de_en_model is None:
                model_name = "Helsinki-NLP/opus-mt-de-en"
                _de_en_tokenizer = MarianTokenizer.from_pretrained(model_name)
                _de_en_model = MarianMTModel.from_pretrained(model_name)
    
    # Tokenize
    inputs = _de_en_tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
    
    # Translate
    translated = _de_en_model.generate(**inputs)
    
    # Decode
    translated_text = _de_en_tokenizer.decode(translated[0], skip_special_tokens=True)
    
    return translated_text

def translate_article(article: Dict[str, Any], target_language: str = "en") -> Dict[str, Any]:
    """
    Translate an article to target language.
    
    Parameters
    ----------
    article : dict
        Article with 'title', 'body', 'language' fields.
    target_language : str
        Target language code (default: "en").
    
    Returns
    -------
    dict
        Article with translated title and body, language set to target.
        Preserves original_language in metadata.
    """
    source_lang = article.get("language", "en")
    
    if source_lang == target_language:
        return article  # No translation needed
    
    translated = article.copy()
    
    if source_lang == "de" and target_language == "en":
        translated["title"] = translate_de_to_en(article.get("title", ""))
        translated["body"] = translate_de_to_en(article.get("body", ""))
        translated["language"] = "en"
        translated["original_language"] = "de"  # Preserve original language
    else:
        # For other language pairs, add as needed
        raise ValueError(f"Translation from {source_lang} to {target_language} not yet supported")
    
    return translated
```

### Phase 2: Update Pipeline to Use Translation

#### 2.1 Update Clustering Pipeline

```python
# src/clustering/cluster_pipeline.py

from llm_engine.multilingual import translate_article

def cluster_articles(articles: List[Dict[str, Any]], ...):
    # Translate non-English articles before clustering
    translated_articles = []
    for article in articles:
        lang = article.get("language", "en")
        if lang != "en":
            # Translate to English
            translated = translate_article(article, target_language="en")
            translated_articles.append(translated)
        else:
            translated_articles.append(article)
    
    # Now all articles are in English - proceed with clustering
    texts = [a.get("text", "") for a in translated_articles]
    embeddings = encode(texts)  # Works on English text
    # ... rest of clustering
```

#### 2.2 Update Summarization Endpoints

```python
# src/api/endpoints/cluster_summary.py

from llm_engine.multilingual import translate_article

# In cluster_summary_endpoint:
articles_for_summarization = []
for art in payload.articles:
    # Translate if needed
    if art.language != "en":
        art = translate_article(art.dict(), target_language="en")
    
    articles_for_summarization.append({
        "id": art.id,
        "text": f"{art.title}. {art.body}".strip(),
        ...
    })
```

### Phase 3: Remove Language Filtering

Remove the language filter in `cluster_pipeline.py`:
```python
# Remove this filter:
# filtered_articles = [a for a in articles if a.get("language", "en") == "en"]

# Replace with translation logic instead
```

---

## Translation Flow

```
┌─────────────────┐
│ German Article  │
│ (language: "de") │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Translate DE→EN │  ← MarianMT (100-200ms, cached)
│ (preserve orig)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ English Article │
│ (language: "en")│
│ (original: "de")│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Summarize     │  ← English text
│   (Individual)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Clustering    │  ← English summaries
│   (SBERT)       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Mixed Cluster   │  ← German + English articles together
│ (same topic)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Cluster Summary │  ← English (represents mixed cluster)
│   Keywords      │  ← English
│  Topic Label    │  ← English
│ Category Label  │  ← English
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  To Frontend    │  ← All English, original_language preserved
└─────────────────┘
```

---

## Key Design Decisions

### ✅ What We're Doing

1. **Translate articles to English** before processing
2. **Keep cluster summaries in English** (clusters are mixed-language)
3. **Preserve original language** at article level (`original_language` field)
4. **Process everything in English** (clustering, summarization, LDA, labeling)
5. **No German-specific preprocessing** (translate first)

### ❌ What We're NOT Doing

1. **NOT translating cluster summaries** to German (clusters are mixed-language)
2. **NOT processing in German** (English processing is better)
3. **NOT using multilingual embeddings** (translate-first is simpler and better)
4. **NOT adding German LDA preprocessing** (translate first, use English tools)

---

## Frontend Data Structure

### What Frontend Receives

```json
{
  "clusters": [
    {
      "cluster_id": 0,
      "category": "Global Politics",
      "subcategory": "US Election Coverage",
      "topic_summary": "English summary...",  // ← English (mixed cluster)
      "articles": [
        {
          "id": "article_1",
          "title": "English title...",        // ← Translated from German
          "body": "English body...",           // ← Translated from German
          "language": "en",                    // ← Current language
          "original_language": "de",          // ← Preserved for display
          "source": "Reuters"
        },
        {
          "id": "article_2",
          "title": "English title...",        // ← Was always English
          "body": "English body...",           // ← Was always English
          "language": "en",
          "original_language": "en",          // ← Preserved for display
          "source": "BBC"
        }
      ],
      "keywords": {
        "lda": ["election", "voting", "campaign"],  // ← English
        "tfidf": ["presidential", "turnout"]       // ← English
      }
    }
  ]
}
```

### Frontend Display Options

**Option 1: Show Everything in English** (Recommended)
- Display all summaries, labels, keywords in English
- Add per-article language badge: "🇩🇪 Originally German"
- Simple, consistent user experience

**Option 2: Language Indicators**
- Display English content
- Show per-article indicator: "DE → EN" badge
- Users know which articles were translated

---

## German LDA Preprocessing: Not Needed

### Answer: **NO, because we translate first** ✅

Since articles are translated to English before LDA:
- ✅ English stopwords work fine
- ✅ English tokenization works fine
- ✅ No need for German lemmatization/stemming
- ✅ No need for German-specific regex

**Recommendation**: Translate first, use existing English preprocessing tools.

---

## Latency & Performance

### Translation Latency

- **First German article**: ~2-5 seconds (one-time model loading)
- **Subsequent German articles**: ~100-200ms each (model cached in memory)
- **English articles**: 0ms (no translation needed)

### Real-World Example

**Processing 50 articles (20 German, 30 English):**
- First German article: 3 seconds (loads model)
- Remaining 19 German articles: 19 × 0.15s = ~3 seconds
- 30 English articles: 0 seconds
- **Total translation overhead: ~6 seconds**

**Translation adds only ~5-10% overhead** to total pipeline time (60-120 seconds).

### Why It's Fast

1. **Model Caching**: Translation model loads once, stays in memory
2. **Parallel Processing**: Multiple articles can be translated simultaneously
3. **Efficient Model**: MarianMT is optimized for speed
4. **Offline Processing**: No API calls, no network latency

---

## Value of Original Language Metadata

### At Article Level: **High Value** ✅

**Benefits:**
- Frontend can show per-article language badges ("🇩🇪 Originally German")
- Users understand content sources
- Analytics: Track content mix (German vs English articles)
- Quality monitoring: Detect translation issues

### At Cluster Level: **Not Needed** ❌

**Why:**
- Clusters contain mixed-language articles (by design)
- Cluster summaries represent mixed content
- Summaries stay in English (consistent)

---

## Implementation Checklist

### Step 1: Translation Infrastructure
- [ ] Install `transformers` library (if not already)
- [ ] Implement `translate_de_to_en()` function
- [ ] Implement `translate_article()` function
- [ ] Add error handling and fallbacks
- [ ] Add caching for translation models (global variables)

### Step 2: Update Pipeline Entry Points
- [ ] Update `cluster_summary_endpoint` to translate articles
- [ ] Update `cluster_incremental_endpoint` to translate articles
- [ ] Update `summarize_clustered_endpoint` to translate articles
- [ ] Update `summarize_batch_endpoint` to translate articles

### Step 3: Remove Language Filtering
- [ ] Remove `if a.get("language", "en") == "en"` filter in `cluster_pipeline.py`
- [ ] Update clustering to accept all languages (after translation)

### Step 4: Update Article Schema
- [ ] Add `original_language` field to Article model (optional)
- [ ] Ensure `original_language` is preserved in translation function

### Step 5: Testing
- [ ] Test translation quality (DE→EN)
- [ ] Test clustering with mixed German/English articles
- [ ] Test LDA keyword extraction on translated articles
- [ ] Test topic/category labeling on translated articles
- [ ] Verify original language is preserved in metadata
- [ ] Verify cluster summaries stay in English (mixed clusters)

### Step 6: Optional Enhancements
- [ ] Add support for more languages (FR, ES, etc.)
- [ ] Add translation quality metrics
- [ ] Add fallback to original language if translation fails
- [ ] Monitor translation latency and optimize if needed

---

## Summary: Final Strategy

### ✅ **Approach: Translate Articles Early, Keep Summaries English**

1. **Translate articles to English** as soon as they enter the pipeline
2. **Process everything in English** (clustering, summarization, LDA, labeling)
3. **Keep cluster summaries in English** (clusters contain mixed-language articles)
4. **Preserve original language** at article level (`original_language` field)
5. **No German-specific preprocessing needed** (translate first)

### Benefits (Supported by Research)
- ✅ **Reduces language bias** (GDELT Project, 2023)
- ✅ **Better cluster coherence** (Santos et al., 2022)
- ✅ **Simpler codebase** (one language)
- ✅ **Better clustering** (same language, normalized representation)
- ✅ **Better LLM results** (English prompts are more mature)
- ✅ **No German LDA preprocessing needed** (translate first)
- ✅ **Stable topics across languages** (Schneider et al., 2023)
- ✅ **Easier to extend** to new languages (just add translation)
- ✅ **Mixed clusters work naturally** (German + English articles together)

### Trade-offs
- ⚠️ Translation latency: ~100-200ms per German article (cached after first use)
- ⚠️ Some translation quality loss (acceptable for news articles, German→EN is high quality)
- ⚠️ Need reliable translation service (MarianMT is free and good quality)

### Research-Backed Decision

**For German articles specifically**, the research strongly supports translate-first because:
1. German→English translation quality is high (typologically similar languages)
2. English embedding models are more mature and better-tuned
3. Reduces language bias in clustering (proven by GDELT Project)
4. Simplifies downstream processing (all components work optimally in English)
5. Mixed-language clusters work naturally (German + English articles cluster together)

---

## References

1. **Schneider, N., Sankaranarayanan, S., & Samet, H. (2023)**. "Cross-lingual Text Clustering in a Large System." Google Research. https://research.google/pubs/cross-lingual-text-clustering-in-a-large-system/

2. **Artetxe, M., Goswami, K., Bhosale, S., Fan, A., & Zettlemoyer, L. (2023)**. "Revisiting Machine Translation for Cross-lingual Classification." ArXiv:2305.14240. https://arxiv.org/abs/2305.14240

3. **Santos, R., Mendes, A., Miranda, S., et al. (2022)**. "Simplifying Multilingual News Clustering Through Projection From a Shared Space." ArXiv:2204.13418. https://arxiv.org/abs/2204.13418

4. **GDELT Project (2023)**. "Embedding Models: Multilingual Embedding Versus Machine Translation + English Embedding." https://blog.gdeltproject.org/embedding-models-multilingual-embedding-versus-machine-translation-english-embedding/

5. **Cross-lingual embedding methods and applications: A systematic review for low-resourced scenarios (2025)**. ScienceDirect. https://www.sciencedirect.com/science/article/pii/S2949719125000330
