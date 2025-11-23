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

## Milestone 2 - 14th Jan: 
**According to project offer:**

Integrated Demonstrator
- Integration of LLM pipeline with frontend interface
- Demonstration of end-to-end workflow from news retrieval to user display.
- Preliminary evaluation results
- Initial system performance and quality report prepared, focusing on functional completeness.

### Goals in detail
Develop a configurable LLM pipeline that supports:
- LLaMa-3 inference
- Topic clustering
- Multilingual summarization (real translation)
- Editorial tone rewriting (neutral / liberal / conservative)
- Real-time filtering (24h, keyword, category)
- Summary quality evaluation and quality report
- End-to-end demonstration with frontend

---

### Timeline

#### PHASE 1 — Research, Structure & Architecture (27 Nov – 17 Dec)

##### WEEK 1 (27 Nov – 2 Dec) - Class Presentation on Dec 3
**Goal: Replace BART with LLaMa-3 + design clustering flow**

**Deliverables**
- Decide which LLaMa-3 variant to use (8B, 3B, Instruct, CPU/GPU constraints)
- Test LLaMa-3 summarization locally
- Add model adapter layer so the pipeline supports multiple models (BART or LLaMa-3)
- Research topic clustering methods: BERTopic, k-means on sentence embeddings, LLaMa-3 cluster prompts (most likely)
- Produce:
llm_engine/model_loader.py
llm_engine/llama_summarizer.py
- Update pipeline diagram to include clustering

Dependencies
- GPU availability decision
- Model hosting decision (local? HF Inference? NLLB for translation?)

##### WEEK 2 (4 Dec – 9 Dec) - Class Presentation on Dec 10
**Goal: Implement clustering + multilingual summarizer**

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

##### WEEK 3 (11 Dec – 16 Dec) - Class Presentation on Dec 17

**Goal: Tone-based rewriting + filtering engine**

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

#### PHASE 2 — Full Integration & Evaluation (18 Dec – 6 Jan)
##### WEEK 4 (18 Dec – 23 Dec) - (24th holiday)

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

##### WEEK 5 (5 Jan – 6 Jan) - Class Presentation Jan 7

**Goal: Final polish, no new features**

**Deliverables**
-Fix all known bugs
- Improve caching (avoid reloading LLaMa model)
- Improve summary length control
- Add optional: max_words, tone, cluster_strategy
- Prepare final demonstration: real-time batch, filtering, clustering + tone, multilingual summarization

#### PHASE 3 — Final Buffer (8 Jan – 13 Jan) - Can also be Milestone 3

**Goal: Stability and documentation**

**Deliverables**
- Final documentation
- Clean codebase
- Add comments + diagrams
- Backup model weights
- Prepare for handover + final client presentation

#### Some notes for next milestones
**Milestone 3**
- weighting
- duplicate detection
- better ranking
- entity-based scoring
- faster inference (Ollama + quantized LLaMA 3)
- optimization for response time under “1000-word limit”
