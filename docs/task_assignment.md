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

#### SPL
**Branch: feature/integration_workflow**

##### Tasks
- Set up n8n workflow:
1. HTTP Trigger → receives crawler data
2. HTTP Request node → calls local FastAPI /summarize
3. File node → writes JSON to /data/output/
- Configure logging nodes in n8n to show success/failure.
- Run end-to-end test with 3–5 sample articles.
- Measure latency and record results in pipeline.log.
- Add model metadata ("model": "LLaMA-3-8B-Quantized") to JSON output.
- Prepare short demo script and test environment for client site.

**Deliverable by Nov 18: fully functional workflow file n8n_workflow.json + 1-minute demo scenario.**

#### TM1 & SPL
**Branch: feature/testing_and_docs**

##### Tasks
- Tune chunk size and verify that longer articles still summarize correctly.
- Test pipeline performance on multilingual inputs (EN/DE).
- Update and polish README.md (setup, usage, dependencies).
- Prepare docs/run_instructions.md and screenshots for demo.
- Cross-check output JSON field consistency with frontend.

Deliverable by Nov 18: updated documentation and validated multilingual pipeline.

#### TM2 & SPL
**Branch: feature/evaluation_logging**

##### Tasks
- Implement evaluation test script using placeholder metrics (ROUGE, BERTScore, BLEU).
- Log average scores for test samples in evaluation_results.json.
- Test pipeline output in n8n environment for correct formatting.
- Collect performance numbers (response time, token length, etc.).
- Create short internal report summarizing evaluation and demo findings.

Deliverable by Nov 18: evaluation summary and performance notes ready for presentation.

| Task                 | Collaborators | Output                           |
| -------------------- | ------------- | -------------------------------- |
| n8n testing          | SPL + TM2    | Working workflow video           |
| Documentation polish | SPL + TM1    | Final README & run guide         |

| Deliverable                                                        | Owner          |
| ------------------------------------------------------------------ | -------------- |
| `/summarize` endpoint integrated with preprocessing + summarizer   | **SPL**       |
| Preprocessing module (`cleaner.py`, `translator.py`, `chunker.py`) | **TM1**        |
| Summarizer module + metric placeholders                            | **TM2**        |
| `n8n_workflow.json` + demo run video                               | **SPL + TM2** |
| Updated `README.md` + `docs/run_instructions.md`                   | **TM1 + SPL** |
| Log files + evaluation notes                                       | **TM2**        |

| Member | Branch                                                      | Merge Target   |
| ------ | ----------------------------------------------------------- | -------------- |
| Lead   | `feature/api_integration` / `feature/integration_workflow`  | `llm-pipeline` |       
| TM1    | `feature/preprocessing_module` / `feature/testing_and_docs` | `llm-pipeline` |      
| TM2    | `feature/summarizer_module` / `feature/evaluation_logging`  | `llm-pipeline` |       




