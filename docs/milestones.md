## Milestone 1 - 26th Nov: Core Pipeline Demo 

First demonstrable version of the data acquisition and summarization pipeline. News crawler, preprocessing, 
and local LLM summarization integrated in n8n workflow

### Goal for Milestone 1: Deliver a working end-to-end news summarization pipeline
News crawler - Preprocessing - Local LLM summarization - Output (via n8n workflow)

### Demo Requirements:
1. Pipeline integrated in n8n
2. FastAPI service running locally
3. Sample news articles flowing from crawler to LLM
4. Output JSON ready for frontend visualization

---

### Timeline
#### Phase 0 - Nov 5th - 11th (Wed - Tue)
##### Tasks
**Deliverable: Pipeline base and repo structure**
- Finalize pipeline base and repo structure
- Implement a mock pipeline. Process sample JSONs
- Real JSON samples
- Pipeline architecture (to be summarized into 1) 

---

#### Phase 1 - Nov 12th - 15th (Wed - Sat) - Core pipeline implementation (Preprocessing + Summarization)
**Deliverable: End-to-end working pipeline on local machine**
Input JSON - Preprocessing - Summarization - Output JSON

##### Tasks
**Working preprocessing  + mock summarization**
- Implement preprocessing functions:
clean_text(): remove HTML tags, normalize spacing (BeautifulSoup4)
detect_language(): use langdetect
translate_text(): MarianMT or stub for non-English
chunk_text(): segment long articles
- Build and test mock summarization (summarizer.py using transformers’ BART model).
- Integrate preprocessing + summarization inside the FastAPI /summarize route.

**To-do**
- Share output format with front-end team
- Evaluate on quality metrics

---

#### Phase 2 - Nov 16th - 18th (Sun - Tue) - n8n Integration + Workflow + Testing
**A. Deliverable: n8n workflow running full data flow**
Crawler - n8n - FastAPI (LLM) - Output - n8n Dashboard

##### Tasks
- Configure n8n workflow
1. HTTP Trigger or File node: receive crawler data
2. HTTP Request node: call your FastAPI /summarize
3. File node: write output JSON to /data/output/
- Test full run with crawler’s sample data.

**B. Deliverable:**
“Core Pipeline Demo” functional and stable
- Updated documentation (README.md)
- 1 demo workflow file (n8n_workflow.json)

##### Tasks
- Full pipeline dry run with 3–5 news samples.
- Tune text chunking size and output format.
- Polish README and other documentation

---

#### Work Done Dump for Phase 0
- Set up the foundation for our LLM (AI) news processing pipeline, which will handle article summaries automatically.
- Installed and configured the main software framework (FastAPI) that lets our pipeline receive data and send results.
- Fixed several setup issues (Python environments, library installation paths, and server errors) until the server successfully ran.
- Created the first mock version of our API – meaning, it can now receive a news article and return a “test summary.”
- Designed the initial project structure (folders for preprocessing, LLM logic, and postprocessing) to keep everyone’s work organized.
- Drafted our README and requirements list so anyone can install and run our code easily later.
- Planned how the pipeline will connect to the news crawler and n8n workflow for integration with other teams.
- Drafted our architecture diagrams
- Wrote a short internal plan for what each of us will focus on next week to reach the November 19 integration milestone.
- Sourced sample news for proper Testing
- LLM-pipeline internal meeting

**Why this matters:**
This is the groundwork that all later stages depend on.
Now that the FastAPI pipeline runs, we can start connecting the real data flow from the crawler, 
and gradually add AI summarization and translation features.

#### Work Done Dump for Phase 1
- Discussed and clarified the role of each team (crawler, n8n, LLM pipeline, frontend).
- Explained that updates run every 5 minutes or less using n8n Cron triggers.
- Defined how n8n selects articles: time window (5 min / 1h / 24h), category, keywords, language, source
- Wrote full JSON schema for article-level input, batch-level request, final summary output, evaluation fields
- Added logic for hierarchical summarization, chunking (400–600 tokens), translation (EN↔DE), preprocessing (HTML cleaning, language detection)
- Formulated error-handling policies invalid JSON, model timeout, empty summary, batch too large
- Clarified the intelligence pipeline steps: filter → rank → cluster → chunk → summarize → merge
- Clarified all open questions for the n8n team.
- Wrote a manual re-run plan for n8n (debug workflow).
- Implemented Preprocessing functions and summarizer module

---
Here is the **exact .md document**, clean, ready to paste into your repository.

---

# Milestone 2 – LLM Pipeline, Clustering & Evaluation

**Delivery Date: 14 January**

---

## **According to Project Offer**

### Integrated Demonstrator

* Integration of LLM pipeline with frontend interface
* Demonstration of end-to-end workflow from news retrieval to user display
* Preliminary evaluation results
* Initial system performance and quality report prepared, focusing on functional completeness

---

# Milestone 2 – High-Level Goals

Develop a configurable and production-ready LLM system that includes:

### **1. LLaMA-3 Summarization Pipeline**

* Containerized LLaMA-3 inference API for n8n
* Updated summarization pipeline with:

  * `summary_length = short | medium | long`
  * configurable style (stretch goal)
  * deterministic summarization
  * improved multi-article aggregation
  * predictable mini-summaries
  * robust mega-summaries with better coverage

### **2. Intelligent Summarization Layer**

* Clustering implemented with SBERT embeddings
* SBERT model: `all-MiniLM-L6-v2` (384-dimensional vectors)
* Articles are clustered **before** summarization
* Cluster-based mega summaries to avoid mixing unrelated topics

### **3. Topic Modeling & Topic Labeling**

* Topic modeling using embeddings
* Hard category comparison from crawler:

  * News, Global Politics, Economics, Sports, Events
* Experiments with:

  * LLaMA topic classification
  * Vector-based topic modeling
  * Blended weighted categories

### **4. Multilingual Support**

* German → English → (optional) German
* Using MarianMT or NLLB
* Fully integrated into summarization pipeline

### **5. Filtering Engine**

Filters exposed by endpoint:

* Time filters: 1h, 24h, 7d
* Category filters
* Geolocation
* Keyword-based (optional)
* ElasticSearch feasibility study
* Max 500 words shown per filter result

### **6. Evaluation Framework**

A full evaluation suite including:

* Coverage Ratio

  * `(articles_present_in_summary / total_articles) * 100`
* ROUGE / BERTScore
* Token efficiency
* Entity retention using spaCy NER
* Faithfulness & redundancy metrics
* Compression ratio
* LLM-as-a-judge rubric
* Pipeline performance:

  * latency
  * clustering time
  * LLM inference time
  * memory & token usage
* Online sources used for evaluation
* Outputs stored in `/data/evaluation/`

### **7. Integration & Infrastructure**

* Full pipeline accessible via containerized API
* No more preprocessing for the LLM team

  * crawler provides clean articles
* Clustering and filtering exposed via endpoints
* Ollama integration (optional alternative to FastAPI)

---

# Milestone 2 Timeline

---

## **PHASE 1 — Research, Structure & Architecture**

27 Nov – 17 Dec**

---

## **WEEK 1 (27 Nov – 2 Dec)**

 *Class Presentation: Dec 3*

### **Goal:** Replace BART with LLaMA-3 + design clustering architecture

### **Deliverables**

* Select LLaMA-3 model variant (3B, 8B, instruct)
* Implement containerized LLaMA inference API
* Add model adapter layer:

  * BART
  * LLaMA
* Update:

  * `model_loader.py`
  * `llama_summarizer.py`
* Add `summary_length` parameter (short/medium/long)
* Research clustering methods:

  * MiniLM embeddings
  * k-means / HDBSCAN
* Update global pipeline diagram to include clustering
* Decide translation model (MarianMT or NLLB)

### **Dependencies**

* GPU availability
* Containerization environment

---

## **WEEK 2 (4 Dec – 9 Dec)**

 *Class Presentation: Dec 10*

### **Goal:** Implement clustering + multilingual summarizer

### **Deliverables**

* Implement embedding extractor (SBERT MiniLM-L6-v2)
* Implement topic clustering service:

  ```
  {
    "cluster_id": 2,
    "cluster_label": "Economy",
    "articles": [...]
  }
  ```
* Add German → English → summarization → back-translation
* Add `summarize_cluster(cluster)`
* Update batch endpoint to include topic + cluster summaries
* Guarantee cluster-based mega summaries
* JSON outputs for frontend

### **Dependencies**

* Clean articles from crawler
* Translation performance validated

---

## **WEEK 3 (11 Dec – 16 Dec)**

 *Class Presentation: Dec 17*

### **Goal:** Tone rewriting + filtering system

### **Deliverables**

* Tone rewriting:

  * neutral
  * liberal
  * conservative
* Tone specified in request:

  ```json
  { "tone": "conservative" }
  ```
* Filtering engine:

  * time
  * categories
  * geolocation
  * keywords
* New endpoints:

  ```
  POST /summarize_clustered
  POST /summarize_with_tone
  POST /filter_articles
  ```
* Topic modeling experiments
* Compare LLaMA categories vs crawler hard categories

### **Dependencies**

* Working clustering
* Working LLaMA summarizer

---

# **PHASE 2 — Full Integration & Evaluation**

18 Dec – 6 Jan**

---

## **WEEK 4 (18 Dec – 23 Dec)**

 *24 Dec holiday*

### **Goal:** Demonstrator + evaluation framework

### **Deliverables**

* Connect LLM → n8n → frontend
* Evaluation module including:

  * ROUGE
  * BERTScore
  * Token efficiency
  * Coverage ratio
  * NER-based entity retention
  * Faithfulness scoring
  * Redundancy detection
* Pipeline performance evaluation
* Store evaluation outputs in `/data/evaluation/`
* Produce formal **Initial Evaluation Report**

### **Dependencies**

* Most M2 features finished pre-Christmas

---

## **WEEK 5 (5 Jan – 6 Jan)**

 *Class Presentation: Jan 7*

### **Goal:** Polish & final stabilization

### **Deliverables**

* Bug fixes
* LLaMA caching improvements
* Better length/coverage control
* Optional configs exposed:

  * `max_words`
  * `tone`
  * `cluster_strategy`
* Prepare final demo:

  * real-time filtering
  * multilingual cluster summaries
  * tone rewriting
  * mega summaries

---

# **PHASE 3 — Final Buffer (8 Jan – 13 Jan)**

### **Goal:** Documentation & Stability

### **Deliverables**

* Final documentation
* Cleaned codebase
* Architecture Diagram v2
* Add comments
* Backup model weights
* Final handover + presentation preparation

---

# Milestone 2 Output Summary

By the end of Milestone 2, the system will support:

* Topic-aware summarization
* Cluster-based mega summaries
* LLaMA-driven summarization
* Multilingual flows
* Tone rewriting
* Time/category/geolocation filters
* Full evaluation suite
* Frontend integration
* Deterministic summary output
* 1000-word summary constraint
* Container-based architecture

---

#### Some notes for next milestones
**Milestone 3**
- weighting
- duplicate detection
- better ranking
- entity-based scoring
- faster inference (Ollama + quantized LLaMA 3)
- optimization for response time under “1000-word limit”
