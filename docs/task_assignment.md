## Milestone 1 (Core Pipeline Demo)
**Timeline: Nov 12 - 18**
**Goal: Deliver working local LLM pipeline + integrated n8n workflow**

#### Terms
- **SPL: Sub-Project Lead**
- **TM1: Team Member 1**
- **TM2: Team Menmber 2**

The LLM Processing Pipeline team will deliver a fully functional local summarization pipeline integrated 
with preprocessing, mock LLM summarization, and an n8n workflow.

- SPL: Oversees system integration, /summarize FastAPI endpoint, and full n8n workflow orchestration.

- TM1: Develops and tests preprocessing components (cleaning, translation, chunking), validates multilingual support, and updates user documentation.

- TM2: Implements summarization logic using the Hugging Face BART model, creates evaluation metric placeholders (ROUGE, BERTScore), and contributes to performance testing and reporting.

The milestone deliverables include a working end-to-end pipeline (Input JSON - Preprocessing - Summarization - Output JSON), tested n8n workflow file (n8n_workflow.json) and updated README and run guide.

#### Important
Each developer pushes independently and submits merge requests to `llm-pipeline` branch for review before merging. This is where the full pipeline will be tested.

---

### Phase 1: Core Pipeline Implementation (Preprocessing + Summarization) - Nov 12 - 15
**Deliverable: End-to-end working pipeline on local machine**

#### SPL
**Focus: System integration, endpoint logic, and team coordination**
**Branch: feature/api_integration**

##### Tasks
- Integrate all preprocessing + summarization modules into /summarize FastAPI route.
- Set up proper imports, error handling, and output JSON schema.
- Implement logging to pipeline.log and standardize log format.
- Write developer comments for future merging.
- Review and merge TM1 + TM2 PRs into your branch after testing.
- Share final output JSON format with frontend team.
- Begin drafting docs/run_instructions.md structure.

**Deliverable by Nov 15: working /summarize endpoint that successfully runs local JSON through the preprocessing + summarizer modules.**

#### TM1 & SPL: Preprocessing
**Focus: Text cleaning, translation, and chunking**
**Branch: feature/preprocessing_module**

##### Tasks
- Implement and test:
clean_text() — remove HTML, normalize spacing (BeautifulSoup4)
detect_language() — using langdetect
translate_text() — placeholder MarianMT call (English <-> German)
chunk_text() — break long articles into segments
- Write small standalone test scripts (tests/test_preprocessing.py).
- Add docstrings and inline comments for all preprocessing functions.
- Push outputs for 2–3 sample JSONs to /data/output/ for validation.
- Document preprocessing flow in docs/preprocessing_notes.md.

**Deliverable by Nov 15: verified preprocessing functions producing clean, segmented text for LLM input.**

#### TM2 & SPL: Summarization & Evaluation Prep
**Focus: LLM summarization logic and metrics evaluation**
**Branch: feature/summarizer_module**

##### Tasks
- Implement mock summarization using Hugging Face transformers (BART model).
- Wrap model into summarizer.py with function summarize_text().
- Add parameters for min_length, max_length, and sampling toggle.
- Test summaries with sample cleaned text from TM1.
- Create placeholder evaluation/metrics.py with functions compute_rouge(), compute_bertscore(), compute_bleu() (skeletons only).
- Document usage examples for the API and summarizer module.

**Deliverable by Nov 15: summarizer module producing valid summaries and ready to integrate with FastAPI.**


| Dependency                    | Coordination                                                     |
| ----------------------------- | ---------------------------------------------------------------- |
| Preprocessing → Summarization | TM1 shares cleaned text samples with TM2 for testing.            |
| Summarizer → API              | SPL merges tested 'summarizer.py' into api_integration branch.   |
| API → Frontend                | SPL finalizes output JSON schema and shares with frontend team.  |

---

### Phase 2: n8n Integration + Workflow + testing - Nov 16 - 18
**Deliverable: Core Pipeline Demo, functional and stable**

#### Tasks
##### SPL
1. Virtual Machine installation and setup
2. Updated and polished README.md (setup, usage, dependencies) and other necessary documentation
3. Defined repository and file structures in preparation for Milestone 2
4. Milestone 2 structure planning and task organisation

##### TM1
1. Virtual Machine installation and setup
2. Sync with the Crawler team, collect and prepare/clean JSON test files for live Demo and save to /data/input. 
You can name it n8n_workflow.json. The articles should be similar. Check notes (slack) from Project lead on clarifications.

##### TM2
1. Virtual Machine installation and setup
2. Configure HTTP Request node to call /mega_summary for n8n
3. Run end-to-end test with similar sample articles to validate coherence. Summary should be in sync 
with summarized content. Do same on cleaned data provided by TM1



| Member | Branch                                 
| ------ | ------------------------------|
| Lead   | `feature/api_integration`     |     
| TM1    | `feature/preprocessing_module`|      
| TM2    | `feature/summarizer_module`   |    


Below is your **fully rewritten & expanded Task Assignment for Milestone 2**, formatted cleanly as a **.md document**, updated to match the NEW TIMELINE you provided, and including all the additional required items:

* LLaMA container inference
* Summary length configuration
* Clustering service
* Evaluation metrics
* Coverage ratio
* Topic modeling
* Category filters
* SBERT embeddings
* Ollama integration
* No preprocessing requirement
* 1000-word constraint
* n8n → API → frontend pipeline
* And more

This is **final, clean, copy-ready Markdown**.

---

# **Milestone 2 – Detailed Task Assignment**

### *LLM Pipeline · Topic Clustering · Evaluation · Frontend Integration*

### **Timeline: 27 Nov 2024 — 13 Jan 2025**

---

# **PHASE 1 — Research, Structure & Architecture**

**27 Nov – 17 Dec**

---

# **WEEK 1 (27 Nov – 2 Dec)**

### *Class Presentation: Dec 3*

### Goal: Replace BART with LLaMA3 + design clustering system

---

## TM1 — Model & Summarization

**Branch:** `feature/llama_integration`

### Tasks

* Select LLaMA-3 variant (3B → CPU or 8B → GPU) and test local inference
* Implement **containerized LLaMA-3 inference API (Dockerfile + docker-compose)** using:

  * Created Dockerfile (Add docker-compose.yml) 
  * Ollama server
  * Expose endpoint: `POST /llama/generate`
  * Must run locally and on VM/server
  * Must be callable from n8n
* Build `model_loader.py` to support dynamic model switching:

  * `bart-large-cnn`
  * `llama-3-instruct`
* Add **summary_length parameter**:

  * `"short"` → 50–100 words
  * `"medium"` → 150–250 words
  * `"long"` → 300–600 words
* Adapt hierarchical summarizer to new LLaMA token window
* Ensure deterministic outputs (`temperature=0.0`)

### Deliverables

* LLaMA inference container operational
* `llama_summarizer.py` + model loader
* BART to LLaMA switching implemented

---

## TM2 — Topic Detection Foundations

**Branch:** `feature/topic_detection_setup`

### Tasks

* Research topic clustering strategies:

  * **SBERT MiniLM-L6-v2** embeddings (384-dim vectors)
  * k-Means / HDBSCAN clustering
  * LLaMA-generated zero-shot topic labels
* Build embedding extractor:

  ```python
  encode(text) → 384-dim vector
  ```
* Test clustering on sample dataset
* Define metadata format per article:

  ```json
  { "article_id": 1, "embedding": [...], "source": "...", "title": "...", "body": "..." }
  ```

### Deliverables

* Embedding extractor prototype
* Initial clustering results on sample data
* Topic label experiments using LLaMA
* Updated architecture diagram (v1)

---

## SPL — Architecture & Coordination

**Branch:** `milestone2-planning`

### Tasks

* Update end-to-end pipeline structure:

  * crawler → clustering → summarization → filters → mega summary → frontend
* Define APIs:

  * `/cluster_summary`
  * `/topic_summary`
  * `/summarize_clustered`
* Finalize branching + Git flow/folder structure
* Update and add documentation on: milestones, tasks, end-points, data format and key requirements.
* Coordinate with n8n team:

  * data format
  * article count per batch
  * word limit expectations

### Deliverables

* Architecture flow
* Full Milestone 2 planning documentations
* Updated repo structure

---

# **WEEK 2 (4 Dec – 9 Dec)**

### *Class Presentation: Dec 10*

### Goal: Implement clustering + multilingual summarization

---

## TM1 — LLaMA Summarizer Tuning

**Branch:** `feature/llama_tuning`

### Tasks

* Implement summarizer with summary_length presets
* Fix prompt templates for:

  * article summary
  * cluster summary
  * mega summary
* Add editorial tone transformation (stretch goal):

  * `"neutral"`
  * `"liberal"`
  * `"conservative"`
* Ensure deterministic LLaMA inference (`temperature=0`)

### Deliverables

* LLaMA summarizer working with length presets
* Tone rewriting (MVP)
* Stable deterministic summaries

---

## TM2 — Topic Clustering

**Branch:** `feature/topic_clustering`

### Tasks

* Implement clustering pipeline:

  ```
  articles → MiniLM embeddings → KMeans → cluster_id
  ```
* Compute LLaMA topic labels from cluster text
* Implement:

  ```python
  summarize_cluster(cluster_articles) → cluster_summary
  ```
* JSON output format:

  ```json
  {
    "cluster_id": 3,
    "cluster_label": "Economy",
    "article_ids": [...],
    "cluster_summary": "..."
  }
  ```

### Deliverables

* Fully working topic clustering module
* JSON cluster outputs for evaluation

---

## SPL — Integration

**Branch:** `milestone2-integration`

### Tasks

* Integrate TM1 + TM2 into unified pipeline
* Add endpoints:

  * `/cluster_summary`
  * `/topic_summary`
* Prepare Dec 10 progress demo
* Update API docs

### Deliverables

* Working clustering + summarization pipeline
* Dec 10 demo output
* Updated Ollama endpoints

---

# **WEEK 3 (11 Dec – 16 Dec)**

### *Class Presentation: Dec 17*

### Goal: Filtering + mega-summary + multilingual flow

---

## TM1 — Translation & Summarization

**Branch:** `feature/translation_tuning`

### Tasks

* Connect MarianMT or NLLB
* German → English → summarization → German (optional)
* Add fallback mode for short articles
* Test hierarchical summarizer on 20–30 article batches

### Deliverables

* Translation pipeline working
* Reliable article-level hierarchical summaries

---

## TM2 — Filtering System

**Branch:** `feature/topic_filtering`

### Tasks

* Implement filtering engine:

  * time (last 24h, last 7 days)
  * category (news, politics, economy, sports, events)
  * geolocation
  * keyword (optional)
* Compare:

  * crawler_category
  * LLaMA topic classification
  * embedding-based topic modeling

### Deliverables

* `/filter_articles` endpoint
* Cluster + filter system working
* JSON outputs compatible with frontend

---

## SPL — End-to-End Testing

**Branch:** `milestone2-end2end`

### Tasks

* Validate full pipeline:

  ```
  input → filter → cluster → summarize → mega_summary → frontend
  ```
* Update documentation for cluster JSON → frontend mapping
* Prepare Dec 17 demo

### Deliverables

* E2E pipeline test results
* Dec 17 demo materials

---

# **PHASE 2 — Integration & Evaluation**

**18 Dec – 6 Jan**

---

# **WEEK 4 (18 Dec – 23 Dec)**

### Goal: Demonstrator + evaluation framework

*(24 Dec holiday)*

---

## TM1 — LLaMA Optimization

**Branch:** `feature/llama_optimization`

* Quantization (4-bit or 8-bit)
* Cache model loads
* Improve inference speed
* Improve summary stability & length control

---

## TM2 — Topic Labeling Improvements

**Branch:** `feature/topic_labeling`

* Improve topic labeling:

  * LLaMA zero-shot labeling
  * cluster-level prompt refinement
* Support multilingual cluster summaries
* Tune category mappings

---

## SPL — Evaluation Suite

**Branch:** `evaluation-suite`

### Metrics to implement

* **ROUGE**
* **BERTScore**
* **Coverage Ratio**
  `(articles_covered / total_articles) * 100`
* **Token efficiency**
* **Compression ratio**
* **NER entity retention**
* **Faithfulness score**
* **Redundancy check**
* **LLM-as-a-Judge evaluations**

### Deliverables

* `/data/evaluation/` dataset
* Evaluation Suite MVP
* Initial Evaluation Report (v1)
* Performance analysis (latency, throughput)

---

# **WEEK 5 (5 Jan – 6 Jan)**

### *Class Presentation: Jan 7*

### Goal: Final stabilization & polish

---

## All Teams — Branch: `release/m2-final`

### Tasks

* Fix all known bugs
* Clean up cluster labeling
* Stabilize filtering rules
* Improve summary length control (≤ 1000 words)
* Prepare final demonstration:

  * multilingual cluster summaries
  * tone rewriting
  * filtering
  * mega summaries
  * deterministic output

### Deliverables

* Milestone 2 final pipeline
* Jan 7 presentation slide
* Milestone 2 Report
* Demo-ready API output samples

---

# **PHASE 3 — WEEK 6 (8 Jan – 13 Jan)**

### Goal: Documentation & final buffer

*Can also count as Milestone 3*

---

## All Members — Branch: `maintenance-week`

### Tasks

* Final documentation
* Architecture diagram v2
* Cleanup & code comments
* Backup model weights
* Final handover preparation

### Deliverables

* Clean, stable codebase
* Documentation v2
* System ready for frontend integration demo

---

# **Milestone 2 FINAL OUTPUTS**

By 14 January, the system will include:

### ✓ LLaMA-based summarization

* summary_length control
* tone control
* stable deterministic output

### ✓ Clustering & Topic Modeling

* SBERT MiniLM embeddings
* cluster_id + cluster_label
* cluster summaries
* mixing of crawler category + LLaMA topic

### ✓ Multilingual Pipeline

* MarianMT / NLLB
* German → English → summary → (optional German)

### ✓ Filtering Engine

* time
* category
* keyword
* region

### ✓ Mega Summaries

* per-cluster and global
* ≤ 1000 words
* coverage guarantee

### ✓ Evaluation Suite

* ROUGE / BERTScore
* Coverage ratio
* NER-based entity retention
* LLM-as-judge evaluation
* Performance report

### ✓ Containerized Architecture

* LLaMA inference API
* All endpoints consumable by n8n & frontend

---






