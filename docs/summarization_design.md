# Summarization Design Document

This document describes the summarization design for the LLM pipeline in milestone 1.  
It captures how the summarizer operates, why hierarchical summarization is required, and how chunking works.  
It also includes the updated two-layer summarization design (Option A and Option B).

---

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

## 2. Required Solution: Two-Layer Hierarchical Summarization

The system uses two layers of summarization:

- **Layer 1**: Within-article summarization  
- **Layer 2**: Across-article summarization (Option A or Option B)

---

### **Layer 1 — Within-Article Summarization**
Used for every article (same for both Option A and Option B).

Process:
1. Chunk the article into 400–500 word chunks with 50-word overlap  
2. Summarize each chunk  
3. Summarize the list of chunk summaries to produce one final per-article summary  

Output of Layer 1:

`[summary_article_1, summary_article_2, ...]`

Both Option A and Option B start from this exact same list.

---

### **Layer 2 — Across-Article Summarization**

There are two strategies, based on how many articles we combine and how much compression is desired.

---

### **Option A — mega_hierarchical**

Input:  
`[summary_article_1, summary_article_2, ...]`

Process:
1. Concatenate all per-article summaries  
2. Treat them as a “long document”  
3. Run `hierarchical_summarize_summaries()`:
   - chunk again  
   - summarize each chunk  
   - summarize the summaries  

Characteristics:
- Applies two full layers of summarization  
- Produces a shorter, more abstract mega-summary  
- Stronger compression → more information loss, but more concise  

---

### **Option B — mega_combined_summarized**

Input:  
`[summary_article_1, summary_article_2, ...]`

Process:
1. For each article, generate a mini-summary (1–2 lines)  
   - Ensures equal weight for each article  
2. Combine all mini-summaries  
3. Run one single BART summarization pass on the combined text  
   - Often does not require heavy chunking  
   - Much less aggressive compression  

Characteristics:
- Produces a longer, richer, more balanced mega-summary  
- Less information loss  
- Better for interpretability and demonstrations  
- Each article contributes a roughly equal amount of information  

---

## 3. Token Safety: Automatic Truncation/Chunking

Because BART has a strict 1024-token input limit, we added an automatic safeguard:

Before calling BART:
- The input text is automatically truncated or chunked to ≤900 tokens  
- Prevents model crashes  
- Some information loss is unavoidable when summarizing many articles  

---

## 4. Chunking Strategy (Design Decisions)

### **4.1 Chunk Size**
We use **400–500 words** because:
1. BART has a strict 1024-token limit  
2. Tokens ≠ words → buffer space required  
3. Sentence boundaries add variability  
4. Overlap adds ~50 extra words  

This ensures safe BART execution without truncation.

### **4.2 Overlap**
Overlap improves:
- coherence  
- transition preservation  
- readability  

Default overlap: **10–20%** (~50 words).

---

## 5. Implementation (summarizer.py)

### Key functions implemented:

| Function | Purpose |
|---------|----------|
| `summarize_text()` | Summarize short text or list of texts using BART |
| `chunk_text()` | Split long text into overlapping chunks |
| `hierarchical_summarize()` | Per-article summarization (Layer 1) |
| `hierarchical_summarize_summaries()` | Option A (Layer 2) |
| `mega_summary()` | Option B (Layer 2) |

All summarization logic stays inside **summarizer.py**.

The testing framework uses:
- `/src/llm_engine/test_summarizer_local.py`  
- Loads all JSON files from `data/input`  
- Applies hierarchical summarization to each article  

---

## 6. Pipeline Integration Notes

The full summarization pipeline is:


```
Raw JSON files
→ preprocessing
→ filtering (time range, categories)
→ summarizer Layer 1 (chunk → summarize → combine)
→ summarizer Layer 2 (Option A or B)
→ postprocessing
→ API output → n8n workflow/DB/UI
```


---

## 7. Future Expansion

- Replace BART with Mistral / LLaMa models  
- Add evaluation metrics (ROUGE, BERTScore)  
- Switch to sentence-based chunking  
- Multi-document summarization improvements  
- Offload heavy inference to GPU server  
- Semantic or TF-IDF weighting during aggregation  
- GPU-based inference for larger models  

---

## 8. Conclusion

Hierarchical summarization is essential for real-world news summarization.  
The updated design introduces two across-article strategies:
- Option A — hierarchical compression  
- Option B — balanced mini-summary aggregation  

This document defines the motivation, design decisions, technical process, and future roadmap for the summarization system.

---

**Author:** Zhixin Mao  
**Branch:** `feature/summarizer_module`  
**Location:** `/docs/summarization_design.md`
