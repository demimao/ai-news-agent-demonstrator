
# Milestone 2 – Detailed Task Assignment

LLM Pipeline · Topic Clustering · Evaluation · Frontend Integration
27 Nov 2024 — 13 Jan 2025

---

# PHASE 1 — Research, Structure & Architecture

27 Nov – 17 Dec

---

# WEEK 1 (27 Nov – 2 Dec)

Class Presentation: Dec 3
Goal: Replace BART with LLaMA3 + design clustering system

---

## TM1 — LLaMA Model & Summarization

**Branch: `feature/llama_integration`**

### Tasks

* Select LLaMA-3 model variant (3B/8B)
* Implement **containerized LLaMA-3 inference API** (Dockerfile + docker-compose)
  Runs Ollama server, exposes `/llama/generate`
* Build `model_loader.py` supporting **BART to LLaMA**
* Add **summary_length** parameter:

  * short = 50–100 words
  * medium = 150–250 words
  * long = 300–600 words
* Adapt hierarchical summarizer to LLaMA token window
* Make all LLaMA outputs deterministic (`temperature = 0.0`)

### Deliverables

* LLaMA inference container fully operational
* `llama_summarizer.py` + adapter layer
* Batch pipeline runs with LLaMA

---

## TM2 — Clustering Foundations

**Branch: `feature/topic_clustering`**

### Tasks

* Research clustering:

  * SBERT MiniLM-L6-v2 embeddings
  * KMeans / HDBSCAN
  * LLaMA topic label prompts
* Implement embedding extractor (`encode()`)
* Produce embedding dataset for sample articles
* First clustering tests + topic label prompts

### Deliverables

* Embedding extractor prototype
* Initial clustering results
* Topic label experiments
* Architecture Diagram v1

---

## SPL — Architecture & Coordination

**Branch: `milestone2-api`**

### Tasks

* Define end-to-end M2 architecture:
  crawler → clustering → summarization → filtering → mega-summary → frontend
* Define API routes:

  * `/cluster_summary`
  * `/summarize_clustered`
  * `/summarize_with_tone`
* Document Git branching strategy
* Align data formats with n8n & Crawler team

### Deliverables

* Updated architecture structure
* M2 planning document
* Updated repo folder conventions

---

# WEEK 2 (4 Dec – 9 Dec)

Class Presentation: Dec 10
Goal: Implement clustering + multilingual summarizer

---

## TM1 — LLaMA Summarizer Tuning

**Branch: `feature/llama_integration`**

### Tasks

* Implement summarizer with summary_length presets
* Refine prompt templates for:

  * article summaries
  * cluster summaries
  * mega summaries
* Add tone rewriting prototype (neutral/liberal/conservative)
* Ensure deterministic inference (temperature=0)

### Deliverables

* Length-controlled LLaMA summarizer
* Tone rewriting MVP
* Stable deterministic outputs

---

## TM2 — Topic Clustering Implementation

**Branch: `feature/topic_clustering`**

### Tasks

* Implement full clustering pipeline:
  embeddings → KMeans/HDBSCAN → cluster_id
* Generate topic labels using LLaMA
* Implement cluster summary function:

  ```python
  summarize_cluster(list_of_articles)
  ```
* Output JSON:

  ```json
  {
    "cluster_id": 3,
    "cluster_label": "Economy",
    "article_ids": [...],
    "cluster_summary": "..."
  }
  ```

### Deliverables

* Working clustering module
* JSON cluster outputs

---

## SPL — Pipeline Integration

**Branch: `milestone2-api`**

### Tasks

* Integrate clustering + summarization pipelines
* Register new API endpoints
* Prepare Dec 10 demo output
* Update API docs

### Deliverables

* Integrated clustering → summarization pipeline
* Demo-ready output samples

---

# WEEK 3 (11 Dec – 16 Dec)

Class Presentation: Dec 17
Goal: Filtering + mega-summary + multilingual support

---

## TM1 — Translation & Summarization Extensions

**Branch: `feature/llama_integration`**

### Tasks

* Integrate MarianMT or NLLB translation
* Support German → English → summarization
* Add fallback mode for short or inconsistent articles
* Test hierarchical summarizer on 20–30 articles

### Deliverables

* Translation pipeline functional
* Stable hierarchical summaries

---

## TM2 — Filtering Engine

**Branch: `feature/filtering_engine`**

### Tasks

* Implement filtering:

  * time-based (24h, 7 days)
  * category-based (news, politics, economy, sports, events)
  * keyword
  * geolocation
* Compare:

  * crawler category
  * LLaMA topic label
  * embedding-based label prediction

### Deliverables

* Filtering API `/filter_articles`
* Filtered clustering JSON outputs

---

## SPL — End-to-End Validation

**Branch: `milestone2-api`**

### Tasks

* Validate full chain:
  input → filter → cluster → summarize → mega-summary
* Prepare Dec 17 demo
* Document mapping for frontend consumption

### Deliverables

* E2E pipeline test logs
* Demo materials

---

# PHASE 2 — Integration & Evaluation

18 Dec – 6 Jan

---

# WEEK 4 (18 Dec – 23 Dec)

Goal: Demonstrator + evaluation framework
(24 Dec holiday)

---

## TM1 — LLaMA Optimization

**Branch: `feature/llama_integration`**

### Tasks

* Quantization (4-bit, 8-bit)
* Improve inference speed + caching
* Better length control and stability

---

## TM2 — Topic Labeling Refinement

**Branch: `feature/topic_clustering`**

### Tasks

* Improve topic label generation with refined LLaMA prompts
* Add multilingual cluster summaries
* Tune mapping between crawler categories and LLaMA topics

---

## SPL — Evaluation Suite

**Branch: `feature/evaluation_suite`**

### Tasks

* Implement:

  * ROUGE
  * BERTScore
  * Coverage Ratio
  * Compression Ratio
  * Token Efficiency
  * NER Entity Retention
  * Redundancy checks
  * Faithfulness (LLM-as-Judge)
* Benchmark performance:

  * inference latency
  * clustering speed
  * pipeline runtime
* Store results in `/data/evaluation/`

### Deliverables

* Evaluation Suite MVP
* Initial Evaluation Report v1

---

# WEEK 5 (5 Jan – 6 Jan)

Class Presentation: Jan 7
Goal: Final stabilization & polish

---

## All Teams

**Branch: `release/m2-final`**
(We keep the final branch for freezing code)

### Tasks

* Fix bugs
* Improve label consistency & filtering accuracy
* Improve final summary length control (≤ 1000 words)
* Final demo preparation

### Deliverables

* Frozen Milestone 2 codebase
* January 7 presentation
* Milestone 2 Report

---

# PHASE 3 — WEEK 6 (8 Jan – 13 Jan)

Goal: Documentation & final buffer
(Can be Milestone 3)

## All Members

**Branch: `maintenance-week`**

### Tasks

* Final documentation
* Architecture Diagram v2
* Code cleanup + comments
* Backup model weights

### Deliverables

* Clean stable codebase
* Documentation v2
* Ready for frontend integration demo

---

# Milestone 2 Final Outputs

## LLaMA Pipeline

* summary_length control
* deterministic summarization
* tone rewriting

## Clustering

* SBERT MiniLM embeddings
* cluster_id + cluster_label
* cluster summaries

## Mega Summaries

* coverage improvements
* ≤ 1000 words

## Filtering

* category
* time
* keyword
* geolocation

## Multilingual Pipeline

* translation layer (DE to EN)

## Evaluation Suite

* ROUGE
* BERTScore
* Coverage ratio
* Entity retention
* Faithfulness scoring

## Containerization

* LLaMA inference via Docker + Ollama
* Endpoints accessible to n8n workflow
