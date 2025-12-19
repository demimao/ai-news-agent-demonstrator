# LLM News Summarization Pipeline

**Milestone 2 — Clustering, Multi-Article Summarization, LLaMA Integration**
**Branch:** `milestone2-api`

This repository contains the LLM-pipeline/backend service for a modular news summarization system.
It powers topic clustering, multi-article summarization, mega summaries, and tone rewriting using **LLaMA 3** and **SBERT**, and integrates with a crawler, n8n workflows, and a frontend application.

This README provides a **high-level technical overview** so engineers can understand the system end-to-end and continue building new features confidently.

---

## **System Overview**

The system is composed of four major parts:

```
Crawler → Database → n8n → LLM-Pipeline/Backend (this repo) → Frontend
                                  ↓
                               LLaMA 3
```

### Component Responsibilities

| Component                            | Responsibility                                                    |
| -----------------------              | ----------------------------------------------------------------- |
| **Crawler**                          | Collects raw news articles and metadata                           |
| **Database**                         | Stores cleaned articles and metadata                              |
| **n8n**                              | Fetches articles, applies filters, triggers backend summarization |
| **LLM-Pipeline/Backend (this repo)** | Clustering, summarization, tone rewriting, LLaMA orchestration    |
| **Frontend**                         | UI, filtering controls, translation, presentation                 |
| **Ollama**                           | Hosts LLaMA 3 for inference                                       |

---

## **Pipeline Flow (End-to-End)**

1. **Crawler** ingests articles and stores them in the database
2. **Frontend or n8n**:

   * applies filters (category, time range, keywords, geo)
   * selects articles to summarize
3. **n8n** sends filtered articles to the backend
4. **Backend**:

   * clusters articles
   * summarizes content using LLaMA
   * generates topic labels
   * produces cluster summaries and/or mega summaries
5. **Frontend**:

   * displays English summaries
   * optionally translates to German
   * renders clusters as sections

The backend does **not** fetch articles and does **not** apply filters itself.

---

## **Core Features**

* Multi-article summarization
* Topic clustering using SBERT + HDBSCAN
* Dynamic, length-controlled summaries
* Mega summaries across clusters
* LLaMA-generated topic labels
* Editorial tone rewriting
* Designed for frontend + n8n orchestration
* English-first, frontend-driven translation

---

## **Length-Controlled Summarization**

Cluster-based summaries automatically scale based on content size:

```
target_words = 200 + (num_clusters × 150)
```

* Hard cap: **1000 words**
* Implemented in `summarize_cluster_with_llama`
* Used in `/cluster_summary` and `/summarize_clustered`

Batch summarization does **not** use length control.

---

## **API Endpoints Used by Frontend & n8n**

### 1. `POST /summarize_batch`

Simple multi-article summary (no clustering).

Used for small article sets.

---

### 2. `POST /cluster_summary`

Clusters articles and generates **one summary per cluster**.

Used for:

* Topic grouping views
* Multi-topic category pages

---

### 3. `POST /summarize_clustered`

Full pipeline:

```
Cluster → Cluster summaries → Mega summary
```

Used for:

* Category pages
* Overall “Top Stories” pages
* Large article sets

Cluster labels are used as **section headers** in the UI.

---

### 4. `POST /summarize_with_style`

Rewrites an existing summary into selected styling and output formats:

Writing Style
* journalistic
* academic
* executive
* linkedIn

Output Formats
* paragraph
* bullet points
* tldr
* sections
<!-- will still be adjusted accordingly -->

---

## **Frontend Integration Notes**

* Frontend **defines the 5 canonical categories** (product taxonomy)
* Backend does not invent categories
* LLaMA may classify summaries into one of the 5 categories <!-- topic discovery for later --> 
* Cluster labels are **not categories** — they are section headers
* Translation happens on the frontend (e.g., MarianMT)
* Backend always returns English output

---

## **Evaluation Integration**

Evaluation is a separate module (upcoming and work-in-progress):

* LLM-as-a-judge
* ROUGE-1 / ROUGE-L
* BERTScore
* Coverage ratio
* Faithfulness
* Redundancy
<!-- will still be adjusted accordingly -->

Evaluation operates on:

* generated summaries
* reference summaries
* stored results for reporting

Evaluation does **not** affect runtime summarization.

---

## **Project Structure**

```
src/
  api/
    endpoints/
      summarize_batch.py
      cluster_summary.py
      summarize_clustered.py
      summarize_with_style.py
      evaluate.py
    schemas.py
    main.py
  llm_engine/
    model_loader.py
    summarizer_llama.py
    multilingual.py
    llama_client.py
    tone_rewriter_llama.py
  clustering/
    cluster_pipeline.py
    embeddings.py
  evaluation/
    evaluation_runner.py
    llm_judge.py
    metrics.py
    pipeline_benchmarks.py
  tests/
  results/
```

---

## **Installation & Local Development**

### Requirements

* Python 3.10+
* Ollama
* Docker (optional)

### Install dependencies

```
pip install -r requirements.txt
```

### Install and run Ollama

```
brew install ollama
ollama pull llama3
ollama run llama3
```

### Run the backend

```
uvicorn main:app --reload --port 8000
```

API docs:

```
http://localhost:8000/docs
```

---

## **Docker**

Build and run:

```
docker build -t news-llm-backend .
docker run -p 8000:8000 news-llm-backend
```

Docker Compose support is planned.

---

## **Roadmap**

* Integrate live data from crawler into n8n workflows
* Full frontend integration with LLM pipeline
* Multilingual evaluation (English & German)
* Evaluation metrics fully wired into reporting
* Initial system performance and quality report
* Docker Compose for multi-service deployment
* Category classification via LLaMA (optional normalization step)

---

## **Contributing**

* Create feature branches for new modules
* Maintain consistent style and naming
* Document new endpoints in `/docs`
* Add tests where applicable to `/tests`
* Add results of tests to `/results`
* Run locally before submitting merge requests


---

## Authors and Acknowledgment
LLM-Processing-Pipeline/Backend Group
Part of the Semantic Technologies Project - LLM News-Based Agent

## Team Members
- Abisola Ajuwon (LLM team lead) 
- Zhixin Mao
- Theresia Palser

---

## **License**

This project is licensed under the **MIT License** unless otherwise specified.

## Project Status
Active Development. Core modules are functional. Integration testing in progress.
