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


## Milestone 1 (LLM Pipeline, Topic Clustering & Evaluation)
**Timeline: Nov 27 - Jan 6**
---

### Phase 1: Core Pipeline Implementation (Preprocessing + Summarization) - Nov 12 - 15
**Deliverable: End-to-end working pipeline on local machine**

#### SPL
**Focus: System integration, endpoint logic, and team coordination**
**Branch: feature/api_integration**

##### Tasks


