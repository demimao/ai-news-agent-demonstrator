
# **API Reference — Milestone 2**

LLM Pipeline • Clustering • Filtering • Summarization • Evaluation
*Version: M2-pre-release (Dec 2024)*

---

# ** Base URL**

```
http://localhost:8000/
```

If using **Ollama containerized inference**, the model service runs on:

```
http://localhost:11434/
```

---

# ** Request Models**

### **Article**

```json
{
  "id": "string",
  "title": "string",
  "body": "string",
  "language": "en",
  "source": "cnn.com",
  "published_at": "2024-11-25T15:30:00Z"
}
```

### **BatchRequest**

```json
{
  "request_id": "uuid-string",
  "filters_used": {}, 
  "tone": "neutral",
  "summary_length": "medium",
  "articles": [ ... ]
}
```

### Accepted `tone` values

```
neutral  (default)
liberal
conservative
```

### Accepted `summary_length` values

```
short     ≈ 120–200 tokens
medium    ≈ 200–450 tokens
long      ≈ 450–800 tokens
```

---

# ** Endpoints Overview**

| Endpoint                       | Purpose                                                          |
| ------------------------------ | ---------------------------------------------------------------- |
| **POST /summarize_batch**      | Simple multi-article summarization (no clustering)               |
| **POST /hierarchical_summary** | Hierarchical summarization of all articles                       |
| **POST /mega_summary**         | Mini-summaries → mega summary                                    |
| **POST /cluster_articles**     | Topic clustering (SBERT → KMeans/HDBSCAN)                        |
| **POST /cluster_summary**      | Summaries per cluster                                            |
| **POST /summarize_clustered**  | End-to-end: filter → cluster → summarize                         |
| **POST /summarize_with_tone**  | Editorial rewrite (neutral/liberal/conservative)                 |
| **POST /evaluate**             | Quality metrics (ROUGE, BERTScore, Coverage Ratio, LLM-as-Judge) |

---

# --------------------------------------------------------

# ** 1. POST /summarize_batch**

### **Basic summarization using LLaMA (no clustering).**

### Request

```json
{
  "request_id": "123",
  "summary_length": "medium",
  "articles": [
    { "id": "1", "title": "A", "body": "text...", "language": "en" }
  ]
}
```

### Response

```json
{
  "request_id": "123",
  "summary_type": "batch",
  "model": "llama3",
  "final_summary": "…",
  "processed_at": "2024-12-01T10:00:00Z"
}
```

---

# --------------------------------------------------------

# ** 2. POST /hierarchical_summary**

Hierarchical chunking → per-chunk summaries → combine.

### Response format

```json
{
  "final_summary": "…"
}
```

Guarantee: **never exceeds 1000 words**.

---

# --------------------------------------------------------

# ** 3. POST /mega_summary**

Mini-summaries → combined → LLaMA mega summary.

### Request

Same as batch.

### Response

```json
{
  "summary_type": "mega_summary",
  "final_summary": "..."
}
```

---

# --------------------------------------------------------

# ** 4. POST /cluster_articles**

Clustering without summarization.

### Description

Uses **SBERT (MiniLM-L6-v2)**:

* Converts articles → 384-dim embeddings
* Runs KMeans/HDBSCAN
* Returns topic clusters with IDs & auto-labels

### Response

```json
{
  "clusters": [
    {
      "cluster_id": 0,
      "label": "Economy",
      "articles": ["1", "5", "7"]
    },
    {
      "cluster_id": 1,
      "label": "Global Politics",
      "articles": ["2","3","8"]
    }
  ]
}
```

---

# --------------------------------------------------------

# ** 5. POST /cluster_summary**

Summarizes each cluster.

### Response

```json
{
  "clusters": [
    {
      "cluster_id": 0,
      "label": "Economy",
      "topic_summary": "...",
      "articles": [ ... ]
    }
  ]
}
```

Cluster summaries typically use **long** summarization.

---

# --------------------------------------------------------

# ** 6. POST /summarize_clustered**

End-to-end pipeline:

Filtering → Clustering → Cluster Summaries → Mega Summary

### Request

```json
{
  "request_id": "abc",
  "summary_length": "medium",
  "tone": "neutral",
  "filters_used": {
    "category": "politics",
    "last_hours": 24
  },
  "articles": [ ... ]
}
```

### Response

```json
{
  "cluster_count": 3,
  "clusters": [
    {
      "cluster_id": 1,
      "label": "US Politics",
      "topic_summary": "…",
      "articles": [...]
    }
  ],
  "mega_summary": "..."
}
```

---

# --------------------------------------------------------

# ** 7. POST /summarize_with_tone**

Editorial rewriting using LLaMA prompt.

### Request

```json
{
  "tone": "conservative",
  "articles": [ ... ]
}
```

### Response

```json
{
  "tone": "conservative",
  "rewritten_summary": "…"
}
```

---

# --------------------------------------------------------

# ** 8. POST /evaluate**

Evaluates summarization quality.

### Metrics Implemented

* **ROUGE-1 / ROUGE-L**
* **BERTScore**
* **Coverage Ratio**
* **Redundancy Score**
* **Entity Retention** (spaCy NER)
* **Faithfulness** (LLM-as-Judge)
* **Compression Ratio**
* **Token efficiency**

### Request

```json
{
  "summary": "system summary...",
  "reference": "gold standard..."
}
```

### Response

```json
{
  "rouge": {
    "rouge1": 0.52,
    "rougeL": 0.45
  },
  "bertscore": 0.72,
  "coverage_ratio": 84.3,
  "entity_retention": 0.91,
  "faithfulness_score": 0.88,
  "comments": "strong coverage, minor redundancy"
}
```

---

# ** Payload Parameters Explained**

| Parameter        | Purpose                                                 |
| ---------------- | ------------------------------------------------------- |
| `summary_length` | Controls length of summaries: short / medium / long     |
| `tone`           | Optional style transformation                           |
| `filters_used`   | Category, keyword, time-range, geolocation              |
| `articles`       | Clean articles from crawler (no preprocessing required) |

---

# ** Word Limit Guarantee**

Every endpoint producing summaries **guarantees ≤ 1000 words**, using controls:

* max_tokens per article summary
* cluster summary cap
* mega summary cap
* fallback compressor if limit exceeded

---

# ** Dependencies (Model Services)**

### SBERT (all-MiniLM-L6-v2)

Used for clustering.

### LLaMA 3 (containerized)

Used for:

* Summarization
* Tone rewriting
* Mega-summaries
* LLM-as-judge for evaluation

---

# ** Error Codes**

| Code  | Meaning                            |
| ----- | ---------------------------------- |
| `422` | Invalid payload                    |
| `500` | LLaMA backend unreachable          |
| `503` | Model loading timeout              |
| `520` | Clustering failed                  |
| `530` | Summary exceeds allowed word count |

---

# ** Versioning & Branching**

| Component       | Branch                      |
| --------------- | --------------------------- |
| LLaMA inference | `feature/llama_integration` |
| Clustering      | `feature/topic_clustering`  |
| Filtering       | `feature/filtering_engine`  |
| Tone rewriting  | `feature/tone_rewrite`      |
| Evaluation      | `feature/evaluation_suite`  |
| API integration | `milestone2-api`            |