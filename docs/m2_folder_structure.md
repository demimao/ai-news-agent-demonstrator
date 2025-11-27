
# Milestone 2 – Folder Structure Sketch

**LLM Pipeline • LLaMA • Clustering • Evaluation • Filtering • API**

This structure reflects:

- LLaMA summarization
- summarization length control
- clustering (SBERT, embeddings, BERTopic/KMeans)
- multilingual flow
- editorial tone rewriting
- evaluation suite
- containerized API for n8n/frontend
- topic modeling + categories
- filtering API
- clean separation between API, models, pipeline & evaluation

---

# **Top-Level Structure**

```
project-root/
│
├── src/
│   ├── api/
│   ├── llm_engine/
│   ├── clustering/
│   ├── evaluation/
│   ├── filtering/
│   ├── models/
│   ├── utils/
│   ├── config/
│   └── main.py
│
├── data/
│   ├── input/
│   ├── cleaned/
│   ├── clustered/
│   ├── evaluation/
│   └── output/
│
├── notebooks/
│
├── docker/
│
├── tests/
│
├── docs/
│
└── requirements.txt
```

---

# **1. `src/` — Main Application Code**

### **`src/api/`**

FastAPI / Ollama endpoints for n8n & frontend.

```
src/api/
│── endpoints/
│   ├── summarize.py
│   ├── summarize_clustered.py
│   ├── summarize_with_tone.py
│   ├── filter_articles.py
│   ├── cluster_summary.py
│   ├── healthcheck.py
│── schemas/
│── router.py
```

---

### **`src/llm_engine/`**

All LLM-related functionality (BART, LLaMA, adapters).

```
src/llm_engine/
│── model_loader.py        (loads bart/llama and switches)
│── llama_summarizer.py    (llama inference)
│── bart_summarizer.py     (legacy fallback)
│── summarization_pipeline.py
│── tone_rewriter.py
│── multilingual.py        (translation logic)
│── aggregation.py         (mini + mega summaries)
│── tokenizer_utils.py
```

---

### **`src/clustering/`**

Topic detection + clustering using embeddings.

```
src/clustering/
│── embedder.py        (SBERT MiniLM model)
│── clusterer.py       (kmeans/hdbscan)
│── topic_labeler.py   (LLaMA topic labeling)
│── cluster_pipeline.py
│── utils.py
```

---

### **`src/filtering/`**

Filtering engine for category, time, keywords, geolocation.

```
src/filtering/
│── time_filter.py
│── category_filter.py
│── keyword_filter.py
│── geo_filter.py
│── elastic_filter.py (optional)
│── filter_pipeline.py
```

---

### **`src/evaluation/`**

Evaluation suite + scripts.

```
src/evaluation/
│── metrics/
│   ├── rouge_metrics.py
│   ├── bertscore_metrics.py
│   ├── coverage.py
│   ├── token_efficiency.py
│   ├── entity_retention.py
│   ├── faithfulness.py
│   ├── redundancy.py
│── pipeline_benchmarks.py
│── evaluation_runner.py
│── llm_judge.py
```

Outputs stored automatically in:
`data/evaluation/`

---

### **`src/models/`**

```
src/models/
│── llm_configs/
│   ├── llama3.yaml
│   ├── bart.yaml
│── tuning/
```

---

### **`src/utils/`**

General-purpose helpers.

```
src/utils/
│── text.py
│── time.py
│── logger.py
│── normalizer.py
│── validators.py
```

---

### **`src/config/`**

```
src/config/
│── settings.py
│── paths.py
│── defaults.yaml
```

---

### **`src/main.py`**

FastAPI/Ollama app initialization
→ imports routers
→ model loading on startup
→ config loading

---

# **2. `data/`**

### Input → processing → clustering → evaluation → output

```
data/
│── input/          (raw articles from crawler)
│── cleaned/        (cleaned text)
│── clustered/      (cluster output json)
│── evaluation/     (metrics, reports, logs)
│── output/         (final summaries)
```

---

# **3. `notebooks/`**

For exploration, clustering experiments, evaluation investigation.

```
notebooks/
│── topic_modeling.ipynb
│── evaluation_experiments.ipynb
│── llama_tests.ipynb
```

---

# **4. `docker/`**

Containerized runtime:

* LLaMA
* API
* embedding model
* evaluation tools

```
docker/
│── Dockerfile.api
│── Dockerfile.llama
│── docker-compose.yaml
│── entrypoint.sh
```

---

# **5. `tests/`**

Unit tests + integration tests.

```
tests/
│── test_summarizer.py
│── test_clustering.py
│── test_filtering.py
│── test_endpoints.py
│── test_evaluation.py
```

---

# **6. `docs/`**

```
docs/
│── API.md
│── M2_architecture.md
│── evaluation_methodology.md
│── summarization_design.md
│── filtering_design.md
│── clustering_flow.md
```

---

# **7. `requirements.txt`**

Include:

```
fastapi
sentence-transformers
transformers
torch
uvicorn
langdetect
spacy
scikit-learn
bert-score
rouge-score
python-dotenv
```

---
