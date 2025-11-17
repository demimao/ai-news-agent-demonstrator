# Summarization Design Document


This document describes the summarization design for the LLM pipeline.  
It captures how the summarizer operates, why hierarchical summarization is required, and how chunking works.





## 1. Problem: Model Context Window Limits

### Why we need hierarchical summarization
Most real-world news articles exceed the maximum input length of many encoder–decoder summarization models.

### BART Constraint
- BART-large CNN limit: ~1024 tokens  
- 1024 tokens ≈ ~700–750 words after tokenization  
- Any text longer than this gets silently truncated by the model  
- This breaks summarization quality for long news articles

### Real Situation in SWP Dataset
- Many articles contain 500–4000+ words
- Some daily batches contain hundreds of articles

Therefore, direct summarization is not possible.  
Hierarchical summarization is required.

---

## 2. Required Solution: Hierarchical Summarization

The solution is a *two-stage summarization pipeline*:

### **Stage 1 — Chunking**
Each long article is split into multiple overlapping chunks.

Parameters:
- **chunk_size:** 400–500 words  
- **chunk_overlap:** 50 words  
This overlap preserves coherence between chunks.

Implementation:  
`chunk_text(text, max_words=400, overlap_words=50)`

### **Stage 2 — Summarize Each Chunk**
Each chunk is summarized individually:

`partial_summaries = [summarize_text(chunk) for chunk in chunks]`

Chunk summaries are short (typically 1–3 sentences each).

### **Stage 3 — Summarize the Partial Summaries**
All chunk summaries are joined:

```
combined = " ".join(partial_summaries)
final_summary = summarize_text(combined)
```

This produces a coherent top-level article summary.

### When hierarchical mode is used
- Automatically used when the article > chunk_size
- Optional flag in `test_summarizer_local.py`

---

## 3. Higher-Level Aggregation: Summarizing Many Articles

Eventually, the system must produce:

> “One daily summary (≤1000 words) of all news articles.”

Given:
- A day may include **100–1000 articles**

Even large LLMs like Mistral-7B or LLaMa-3 (4k–8k token limits)  
**cannot fit all article texts in a single model call**.

Thus, hierarchical summarization is also required across **all** articles:

```
article → chunk summaries → article summary
all article summaries → mega summary
```

---

## 4. Chunking Strategy (Design Decisions)

### **4.1 Chunk Size**
We use **400–500 words** because:
1. BART has a strict 1024-token limit
2. Tokens ≠ words → we need buffer space
3. Sentence boundaries may add extra tokens
4. Overlap adds 50 extra words

This allows safe BART execution without truncation.

### **4.2 Overlap**
Overlap improves:
- coherence
- transition preservation
- readability

Default overlap: **10–20%** (~50 words).


---

## 5. Weighting / Scoring of Chunks (Future Work)

For now we use **equal weight**:
```
final_summary = summarize(" ".join(all_chunk_summaries))
```

More advanced logic (Milestone 2):
- prioritizing first paragraphs
- weighting named-entity dense chunks
- TF-IDF weighting
- semantic relevance weighting via sentence-transformers

We intentionally avoid premature optimization at this stage.

---

## 6. Implementation (summarizer.py)

### Key functions implemented:

| Function | Purpose |
|---------|----------|
| `summarize_text()` | Summarize short text or list of texts using BART |
| `chunk_text()` | Split long text into overlapping chunks |
| `hierarchical_summarize()` | Perform multi-level summarization |

All summarization logic stays inside **summarizer.py**.

The testing framework uses:

- `/src/llm_engine/test_summarizer_local.py`
- loads all JSON files from `data/input`
- applies hierarchical summarization to each article

---

## 7. Pipeline Integration Notes

The full summarization pipeline will be:

```
Raw JSON files
→ preprocessing
→ filtering (time range, categories)
→ summarizer (chunk + summarize + combine)
→ postprocessing
→ API output → n8n workflow/DB/UI
```

---

## 8. Future Expansion

- Replace BART with Mistral / LLaMa models
- Add evaluation metrics (ROUGE, BERTScore)
- Switch to sentence-based chunking
- Support summarizing multi-document batches into a single global summary
- Offload heavy inference to GPU server

---

## 9. Conclusion

Hierarchical summarization is essential for real-world news summarization.  
Without it, no existing model—even modern large LLMs—can handle the size and volume of our input data.

This document defines:
- motivation  
- design decisions  
- technical process  
- future roadmap  

It ensures the summarization module is well-defined and ready for integration.

---

**Author:** Zhixin Mao  
**Branch:** `feature/summarizer_module`  
**Location:** `/docs/summarization_design.md`
