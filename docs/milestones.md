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
- Finalize pipeline base and repo structure ✅
- Implement a mock pipeline. Process sample JSONs ✅
- Real JSON samples ✅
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
- Log steps and outputs (in pipeline.log).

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
- Create logging nodes in n8n to track flow success/failure.
- Optimize response time.

**B. Deliverable:**
“Core Pipeline Demo” functional and stable
- Updated documentation (README.md)
- 1 demo workflow file (n8n_workflow.json)
- 1-minute summary video or live workflow ready for presentation

##### Tasks
- Full pipeline dry run with 3–5 news samples.
- Measure summarization latency + log errors.
- Tune text chunking size and output format.
- Add model metadata in output JSON (model: "LLaMA-3-8B-Quantized").
- Polish README and create a short internal user guide (docs/run_instructions.md).
- Prepare 1–2 demo scenarios for presentation.

---

#### Phase 3 - 20th - 24th (Thur - Mon) - Demo preparation only
- Polish n8n workflow (color-coded nodes, labeled paths)
- Add slides/screenshots showing system architecture
- Rehearse demo (simulate live run using 2–3 sample articles)
- Confirm FastAPI runs smoothly on client’s hardware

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


#### Some notes for next milestones
**Milestone 2**
- Model LLaMa 3
- clustering per topic
- multilingual summarization
- real-time “last 24 hours” filtering
- category filtering
- keyword filtering
- evaluation of summary quality
- backend → frontend integration

**Milestone 3**
- weighting
- duplicate detection
- better ranking
- entity-based scoring
- faster inference (Ollama + quantized LLaMA 3)
- optimization for response time under “1000-word limit”
