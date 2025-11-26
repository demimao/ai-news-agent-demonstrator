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


## Milestone 2 (LLM Pipeline, Topic Clustering & Evaluation)
**Timeline: Nov 27 - Jan 6**

Phase 1: Nov 27 - Dec 16 (Research, Structure & Architecture)
Phase 2: Dec 18 - Jan 6 (Full Integration & Evaluation)
Phase 3: Jan 8 - Jan 13
---

### Phase 1: Research, Structure & Architecture - Nov 27 - Dec 17
---
#### WEEK 1 (27 Nov – 2 Dec) - Class Presentation on Dec 3
**Overall Goal: Replace BART with LLaMa-3 + design clustering/topic detection flow**

**Deliverables**

- Decide which LLaMa-3 variant to use (8B, 3B, Instruct, CPU/GPU constraints)
- Test LLaMa-3 summarization locally
- Add model adapter layer so the pipeline supports multiple models (BART or LLaMa-3)
- Research topic clustering methods: BERTopic, k-means on sentence embeddings, LLaMa-3 cluster prompts (most likely)
- Produce:
llm_engine/model_loader.py
llm_engine/llama_summarizer.py
- Update pipeline diagram to include clustering

**Dependencies**

GPU availability decision
Model hosting decision (local? HF Inference? NLLB for translation?)

##### Tasks

###### SPL

###### TM1

###### TM2

---

#### WEEK 2 (4 Dec – 9 Dec) - Class Presentation on Dec 10
**Overall Goal: Implement clustering + multilingual summarizer**

**Deliverables**
- Implement topic detection & clustering
- Output format:
```
{
  "topic": "Economy",
  "articles": [...],
  "topic_summary": "..."
}
```
- Add German → English → German translation using MarianMT or NLLB
- Implement summarize_cluster(cluster) function
- Update batch endpoint to detect language, cluster, summarize per cluster and merge final output

**Dependencies**
- Preprocessing must support multilingual cleaning
- Translation models must load without performance issues

##### Tasks

###### SPL

###### TM1

###### TM2

---

#### WEEK 3 (11 Dec – 16 Dec) - Class Presentation on Dec 17

**Overall Goal: Tone-based rewriting + filtering engine**

**Deliverables**

- Add editorial rewrites: neutral, liberal, conservative
- Configurable via payload:

```json
{ "tone": "conservative" }
```

- Implement filtering engine: last 24h, last 1h, category filters, keywords
- Create new endpoints:

```
POST /summarize_clustered
POST /summarize_with_tone
```

**Dependencies**
- Clustering & summarization must already be stable
- LLaMa-3 inference latency tested

##### Tasks

###### SPL

###### TM1

###### TM2

---

### PHASE 2 — Full Integration & Evaluation (18 Dec – 6 Jan)
---
#### WEEK 4 (18 Dec – 23 Dec)

**Goal: Integrated demonstrator + evaluation framework**

**Deliverables**
- Connect LLM pipeline to frontend UI
- Create evaluation module: Lenght-based metrics, Readability metrics, LLM-as-judge rubric
Store every summary in /data/evaluation/
- Performance report: Latency per model, Latency per batch, Memory usage, Quality comparison (BART vs LLaMa-3)
- As requested by the client: Academic evaluation metrics, which could measure the drift of "topics" given by that the 
“specialized” sources (such as TechCrunch, Engadget, ZDNet, Tech.eu, etc. as opposed to more "proper" news and 
show us that difference in a nice slide in the MS2 presentation.

**Dependencies**
- All M2 features implemented before Christmas

##### Tasks

###### SPL

###### TM1

###### TM2

---

#### WEEK 5 (5 Jan – 6 Jan) - Class Presentation Jan 7

**Goal: Final polish, no new features**

**Deliverables**
-Fix all known bugs
- Improve caching (avoid reloading LLaMa model)
- Improve summary length control
- Add optional: max_words, tone, cluster_strategy
- Prepare final demonstration: real-time batch, filtering, clustering + tone, multilingual summarization

##### Tasks

###### SPL

###### TM1

###### TM2

---

### PHASE 3 — Final Buffer (8 Jan – 13 Jan) - Can also be Milestone 3

**Goal: Stability and documentation**

**Deliverables**
- Final documentation
- Clean codebase
- Add comments + diagrams
- Backup model weights





