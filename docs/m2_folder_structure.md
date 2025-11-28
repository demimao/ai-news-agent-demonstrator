# **Milestone 2 – Folder Structure (Final Version)**

**LLM Pipeline • LLaMA (Ollama) • Clustering • Filtering • Evaluation • API**

---

# **Top-Level Project Layout**

```txt
project-root/
│
├── src/
│   ├── api/
│   ├── llm_engine/
│   ├── clustering/
│   ├── filtering/
│   ├── evaluation/
│   ├── models/
│   ├── utils/
│   ├── config/
│   └── main.py
│
├── data/
│   ├── input/
│   ├── clustered/
│   ├── evaluation/
│   ├── output/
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

# **1. `src/` — Application Code**

---

## **`src/api/` – All API Endpoints (FastAPI)**

Handles communication with n8n + frontend.

```txt
src/api/
│── endpoints/
│   ├── summarize.py
│   ├── hierarchical_summary.py
│   ├── mega_summary.py
│   ├── cluster_articles.py
│   ├── cluster_summary.py
│   ├── summarize_clustered.py
│   ├── summarize_with_tone.py
│   ├── filter_articles.py
│   ├── evaluate.py
│   ├── healthcheck.py
│
│── schemas/
│── router.py
```

---

## **`src/llm_engine/` – LLaMA Client + Summarization Pipeline**

LLaMA is **not loaded locally** — communication is via **Ollama REST API**.

```txt
src/llm_engine/
│── llama_client.py              # sends prompts to Ollama (model = llama3)
│── summarizer_llama.py          # wrap summarization logic
│── summarization_pipeline.py    # summary_length logic (short/medium/long)
│── tone_rewriter.py             # editorial rewriting
│── multilingual.py              # translation (fallback/optional)
│── aggregation.py               # hierarchical & mega-summary logic
│── model_loader.py              # legacy support for BART if needed
```

Prompts stored here:

```txt
src/llm_engine/prompts/
│── summary_short.txt
│── summary_medium.txt
│── summary_long.txt
│── tone_conservative.txt
│── tone_liberal.txt
│── mega_summary.txt
```

---

## **`src/clustering/` – Topic Clustering**

Uses **SBERT MiniLM-L6-v2** (384-dim embeddings) + KMeans/HDBSCAN.

```txt
src/clustering/
│── embedder.py         # SBERT sentence embeddings
│── clusterer.py        # KMeans or HDBSCAN
│── topic_labeler.py    # auto-label clusters (LLaMA prompt)
│── cluster_pipeline.py # end-to-end clustering flow
│── utils.py
```

---

## **`src/filtering/` – Filtering Engine**

Filtering by:

* category
* keywords
* time windows
* geolocation
* optional elastic filtering

```txt
src/filtering/
│── time_filter.py
│── category_filter.py
│── keyword_filter.py
│── geo_filter.py
│── filter_pipeline.py
```

---

## **`src/evaluation/` – Evaluation Suite**

Metrics required in Milestone 2:

* ROUGE
* BERTScore
* Coverage ratio
* Token efficiency
* Redundancy score
* Entity retention (NER)
* Faithfulness (LLM-as-judge)

```txt
src/evaluation/
│── metrics/
│   ├── rouge_metrics.py
│   ├── bertscore_metrics.py
│   ├── coverage.py
│   ├── token_efficiency.py
│   ├── entity_retention.py
│   ├── redundancy.py
│   ├── faithfulness.py
│
│── pipeline_benchmarks.py
│── evaluation_runner.py
│── llm_judge.py
```

Outputs stored in `data/evaluation/`.

---

## **`src/models/` – Model Config Files**

```txt
src/models/
│── llm_configs/
│   ├── llama3.yaml     # inference settings for Ollama
│   ├── bart.yaml       # legacy fallback
│── tuning/
```

---

## **`src/utils/` – Utilities**

```txt
src/utils/
│── text.py
│── logger.py
│── time.py
│── validators.py
│── normalizer.py   # NOTE: now minimal, no heavy preprocessing
```

---

## **`src/config/` – Global Settings**

```txt
src/config/
│── settings.py
│── paths.py
│── defaults.yaml
```

---

## **`src/main.py`**

* FastAPI initialization
* Router registration
* Loads SBERT embeddings
* Connects to Ollama

---

# **2. `data/` – Pipeline Files**

```txt
data/
│── input/          # articles from crawler (cleaned)
│── clustered/      # cluster results
│── evaluation/     # rouge/bertscore/coverage reports
│── output/         # final summaries
```

No preprocessing folder is needed.

---

# **3. `notebooks/` – Experiments**

```txt
notebooks/
│── topic_modeling.ipynb
│── clustering_eval.ipynb
│── llama_summarization_tests.ipynb
│── evaluation_experiments.ipynb
```

---

# **4. `docker/` – Containers**

Two services:

* FastAPI backend
* Ollama model service

```txt
docker/
│── Dockerfile.api
│── Dockerfile.ollama
│── docker-compose.yaml
│── entrypoint.sh
```

---

# **5. `tests/`**

```txt
tests/
│── test_summarizer.py
│── test_llama_client.py
│── test_clustering.py
│── test_filtering.py
│── test_endpoints.py
│── test_evaluation.py
```

---

# **6. `docs/`**

```txt
docs/
│── API.md
│── M2_architecture.md
│── evaluation_methodology.md
│── summarization_design.md
│── clustering_flow.md
│── filtering_design.md
│── tone_rewriting.md
```

---

# **7. `requirements.txt` (Final)**

✔ Updated for Ollama-based LLaMA (no torch/accelerate needed)
✔ Minimal, clean, correct

```txt
fastapi
uvicorn[standard]

# Clustering + Embeddings
sentence-transformers
scikit-learn

# Evaluation
bert-score
rouge-score
spacy

# JSON + config
python-dotenv
pydantic

# HTTP
requests
```

*(No PyTorch, no accelerate, no transformers for inference — because LLaMA runs in Ollama.)*
