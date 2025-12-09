# API Reference — Milestone 2

LLM Pipeline • Clustering • Multi-Article Summarization • Mega Summaries  
Branch: `milestone2-api`  
Version: M2-pre-release (Dec 2025)

---

# Base URLs

| Service | URL |
|---------|-----|
| Backend API | `http://localhost:8000/` |
| Ollama (LLaMA 3 inference) | `http://localhost:11434/` |

Before using any summarization endpoint, ensure LLaMA is running:

```sh
ollama run llama3
````

---

# Request Models

## Article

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

---

# Length-Controlled Summarization (Milestone 2)

Milestone 2 removes fixed-length presets (short/medium/long).
Cluster-based summarization now uses a dynamic target-length formula:

```
target_length_words = base + (num_clusters × words_per_cluster)
```

Where:

```
base = 200 words
words_per_cluster = 150 words
maximum = 1000 words
```

Examples:

| num_clusters | Target Length  |
| ------------ | -------------- |
| 1            | 350 words      |
| 3            | 650 words      |
| 5            | 950 words      |
| 6+           | capped at 1000 |

This system is used in:

* `summarize_cluster_with_llama`
* `mega_summary_from_article_summaries`

Batch summarization does not use length control.

---

# Endpoints Overview (Milestone 2)

| Endpoint                    | Purpose                                            |
| --------------------------- | -------------------------------------------------- |
| POST `/summarize_batch`     | Simple multi-article summarization (no clustering) |
| POST `/cluster_summary`     | Cluster articles and summarize each cluster        |
| POST `/summarize_clustered` | Cluster → cluster summaries → mega-summary         |
| POST `/summarize_with_tone` | Editorial tone rewriting (LLaMA)                   |
| (Planned) `/evaluate`       | ROUGE / BERTScore / coverage / faithfulness        |

Removed in Milestone 2:
`hierarchical_summary`, `mega_summary`, `mega_summary_v2`.

---

# 1. POST /summarize_batch

Simple multi-article summarization.
Merges all article text and produces a single LLaMA summary.

### Request

```json
{
  "request_id": "123",
  "filters_used": {},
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
  "filters_used": {},
  "article_count": 1,
  "language": "en",
  "model": "llama3",
  "final_summary": "...",
  "summary_acc_to_source": "...",
  "processed_at": "2024-12-01T10:00:00Z"
}
```

### Behavior

* Merges articles
* Summarizes using unified LLaMA backend
* Adds “According to source…” tagline (still being refined)
* No clustering or tone rewriting

---

# 2. POST /cluster_summary

Clusters articles and returns one summary per cluster.

Uses:

* SBERT MiniLM-L6-v2 for embeddings
* HDBSCAN clustering
* LLaMA summarizer with dynamic length control
* LLaMA topic labeler

### Request

```json
{
  "request_id": "abc123",
  "filters_used": {},
  "articles": [ ... ]
}
```

### Response

```json
{
  "request_id": "abc123",
  "summary_type": "cluster_summary",
  "cluster_count": 2,
  "clusters": [
    {
      "cluster_id": 0,
      "label": "Economy",
      "topic_summary": "...",
      "articles": [ ... ]
    }
  ],
  "processed_at": "2024-12-01T11:00:00Z"
}
```

### Behavior

* Embeds and clusters articles
* Generates summaries using length-control
* Labels each cluster
* Returns full article grouping per cluster

---

# 3. POST /summarize_clustered

Full summarization pipeline:

Cluster → cluster summaries → combined mega-summary

### Request

```json
{
  "request_id": "789xyz",
  "filters_used": {},
  "articles": [ ... ]
}
```

### Response

```json
{
  "request_id": "789xyz",
  "summary_type": "clustered_mega_summary",
  "cluster_count": 3,
  "clusters": [
    {
      "cluster_id": 1,
      "label": "US Politics",
      "topic_summary": "...",
      "articles": [
        { "id": "A1", "title": "..." }
      ]
    }
  ],
  "mega_summary": "...",
  "processed_at": "2024-12-01T11:30:00Z"
}
```

### Behavior

* Performs clustering
* Summarizes each cluster (length-controlled)
* Combines cluster summaries into a mega-summary
* Returns structured clusters + final mega-summary

---

# 4. POST /summarize_with_tone

Editorial rewriting of an input summary or article set.
Uses LLaMA tone adaptation for:

* neutral
* liberal
* conservative
* formal
* conversational
* concise

### Request

```json
{
    "tone": "conversational",
    "additional_tones": ["formal", "concise"],
    "articles": [...]
}
```

### Response

```json
{
    "initial_summary": "The original summary text...",
    "tone_versions": [
        {
            "tone": "conversational",
            "rewritten_summary": "..."
        },
        {
            "tone": "neutral",
            "rewritten_summary": "..."
        },
        {
            "tone": "concise",
            "rewritten_summary": "..."
        }
    ]
}
```

### Behavior

* Implemets Summarization
* Only rewrites tone using LLaMA

---

# Removed Endpoints (No Longer Available)

| Endpoint                | Status  |
| ----------------------- | ------- |
| `/hierarchical_summary` | Removed |
| `/mega_summary`         | Removed |
| `/mega_summary_v2`      | Removed |

Replaced by modern LLaMA summarizers:

* `/summarize_batch`
* `/cluster_summary`
* `/summarize_clustered`

---

# Model & Pipeline Dependencies

### SBERT MiniLM-L6-v2

* 384-dim embeddings
* Used for article clustering

### LLaMA 3 via Ollama

Used for:

* Summarization
* Cluster summaries
* Mega summaries
* Topic labeling
* Tone rewriting

Requires:

```sh
ollama run llama3
```

---

# Error Codes

| HTTP Status | Meaning                   |
| ----------- | ------------------------- |
| 422         | Invalid payload           |
| 500         | LLaMA backend unreachable |
| 520         | Clustering failure        |
| 530         | Word limit exceeded       |

---

# Versioning & Branches

| Component         | Branch                      |
| ----------------- | --------------------------- |
| API integration   | `milestone2-api`            |
| Clustering        | `feature/topic_clustering`  |
| LLaMA Integration | `feature/llama_integration` |
| Evaluation        | `feature/evaluation_suite`  |
| Filtering engine  | `feature/filtering_engine`  |

---

# Summary

Milestone 2 includes:

| Feature                            | Status                 |
| ---------------------------------- | ---------------------- |
| LLaMA unified summarization        | Active                 |
| Simple multi-article summarization | `/summarize_batch`     |
| Topic clustering                   | HDBSCAN + SBERT        |
| Per-topic summaries                | `/cluster_summary`     |
| End-to-end clustered summarization | `/summarize_clustered` |
| Dynamic word-length control        | Implemented            |
| Editorial tone rewriting           | `/summarize_with_tone` |
| Evaluation suite                   | Coming soon            |
| Legacy endpoints removed           | Completed              |

```
