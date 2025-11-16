# **n8n Workflow Specification – From Articles to Mega-Summary**

This document explains **how data flows** from the crawler → n8n → LLM pipeline → frontend.
It includes the full data story, responsibilities, input/output expectations, failure handling, and open questions.

---

# **1. Responsibilities Overview**

| Task                                            | Responsibility         |
| ----------------------------------------------- | ---------------------- |
| Crawling news                                   | Crawler Team           |
| Cleaning raw HTML (first pass)                  | Crawler Team           |
| Generating article-level JSON                   | Crawler Team           |
| Determining time window (last 1h / 24h / 5 min) | n8n / LLM Pipeline     |
| Applying keyword/category filters               | n8n / LLM Pipeline     |
| Creating `request_id`                           | n8n / LLM Pipeline     |
| Packaging batch JSON request                    | LLM Pipeline           |
| Summarization (hierarchical LLM)                | LLM Pipeline           |
| Evaluation (optional Milestone 2)               | LLM Pipeline           |
| Sending summary to frontend                     | Backend + LLM Pipeline |

---

# **2. Data Story (Narrative)**

This describes exactly *what happens step-by-step* from crawler output → final summary.

---

## **2.1 When does the workflow begin?**

The summarization cycle begins when:

* **Crawler finishes writing new articles** (continuous process)
* **n8n Cron node triggers every < 5 minutes**
* **Optionally:** manual workflow trigger for debugging

The system is not prompt-driven.
It is a **click-based, filter-driven summarization system** refreshed automatically.

---

## **2.2 What does n8n fetch, and in what shape?**

n8n fetches article JSON from the crawler output store.

Expected format per article:

```json
{
  "id": "BBC-2025-001",
  "title": "Article title",
  "body": "Full article text...",
  "language": "en",
  "source": "BBC",
  "category": "politics",
  "published_at": "2025-11-12T12:31Z"
}
```

n8n retrieves either:

* a **batch of articles matching a time window**
  (last 5 min, last 1 hour, last 24 hours)

* **only new articles since last run**

* **filtered by category/keyword/source**
  (technology, sports, AI, Germany, etc.)

---

## **2.3 Where does the prompt come in?**

Users do **not** provide prompts.
This is not a chatbot.

The LLM pipeline internally constructs automated prompting:

* **per chunk summarization prompt**
* **final mega-summary prompt**

n8n passes the **articles + filters**, not a natural-language prompt.

* n8n creates a request_id (e.g. summary_batch_2025-11-12T15:30Z).
* It wraps the filtered articles and filters into this structure:

```json
{
  "request_id": "summary_batch_2025-11-12T15:30Z",
  "filter": {
    "time_window": "last_24_hours",
    "category": "politics",
    "keywords": ["election", "vote"]
  },
  "options": {
    "style_version": "neutral", 
    "sentiment_target": "none"
  },
  "articles": [ … article objects …]
}
```

**HTTP Request node -> POST /summarize_batch on our FastAPI service.**

---

## **2.4 What transformations occur in the LLM pipeline? (not inside n8n)**

Sequence of transformations:

1. **Cleaning**

   * remove HTML
   * normalize whitespace
   * fix encoding issues

2. **Language Handling**

   * detect EN/DE
   * translate if needed (EN<->DE)

3. **Chunking**

   * long combined text is split into 400–600 token segments
   * overlap optional for context preservation

4. **Summarization (hierarchical)**

   * summarize each chunk
   * summarize chunk summaries to produce the final mega-summary

5. **Postprocessing**

   * attach metadata
   * optional sentiment/style adjustments
   * build final structured JSON

---

## **2.5 Persistence across steps**

Where data may be stored:

| Step                      | What is Stored      | Where                                                  |
| ------------------------- | ------------------- | ------------------------------------------------------ |
| Raw articles              | Provided by crawler | Crawler storage / n8n input                            |
| Cleaned text              | Optional            | In-memory only (Milestone 1)                           |
| Chunk summaries           | Optional            | In-memory only (Milestone 1), file storage Milestone 2 |
| Final mega-summary        | Yes                 | `/data/output/` or DB                                  |
| Failed runs               | Yes                 | `/data/output/failed/` or DB                           |

---

## **2.6 This repeats every < 5 minutes**
   * New articles come in from the crawler.
   * n8n re-runs the workflow with updated time windows.
   * Summaries get refreshed automatically.


## **2.7 Where can human intervention occur?**

    * Manually trigger a re-run in n8n
    * Adjust filter parameters
    * Modify prompt template (Milestone 2/3)
    * Debug failed runs
    * Re-generate summaries with new settings

---

# **3. Step-by-Step: Inputs, Outputs, Risks**

Below is the full list needed by the n8n team.

---

### **Step 1:  Trigger (n8n)**

**Input:**
Nothing (Cron or manual trigger)

**Output:**
Current timestamp (`now`)

**Possible Problems:**

* Cron misconfigured
* Workflow runs too frequently/not frequently enough

---

### **Step 2: Fetch Articles**

**Input:**

* Current timestamp (now)
* Time window (e.g., last 5 minutes)
* Optional filters: category, keywords, language

**Output:**

* Array of article JSONs

Array of article JSONs, each like:

```json
 {
  "id": "BBC-2025-001",
  "title": "Article title",
  "body": "Full text...",
  "language": "en",
  "source": "BBC",
  "published_at": "2025-11-12T12:31Z"
}
```

**Possible Problems:**

* Crawler storage unavailable (network/DB eror)
* No new articles found in that time window
* Missing fields like `body` or `title`

---

### **Step 3: Prepare Batch Request**

**Input:**

* Article array
* Filters
* Style and sentiment options (if provided)
* Timestamp

**Output:**
JSON to send to LLM:

```json
{
  "request_id": "summary_batch_2025-11-12T15:30Z",
  "filter": { ... },
  "options": {
    "style_version": "neutral",
    "sentiment_target": "none"
  },
  "articles": [ ... ]
}
```

**Possible Problems:**

* Too many articles
* Oversized request body
* Missing required fields

---

### **Step 4: Call LLM FastAPI**

**Input:**
Batch JSON

**Output:**
Final summary JSON or error JSON

**Possible Problems:**

* Timeout
* 500 error from FastAPI.
* Invalid JSON response (should not happen if backend uses Pydantic).


---

### **Step 5: Inside FastAPI - Preprocess & Summarize**
(This is mostly for understanding. n8n doesn’t implement this, but needs to know the flow.)


**Input:**
Batch LLM Summzary JSON from n8n (request_id, filter, options, articles).

**Processing sequence (simplified):**
* Clean each article text (remove HTML, normalize spacing).
* Detect language; translate if needed.
* Concatenate relevant article texts (or group/cluster if implemented later).
* Chunk into segments (~400–500 tokens, with overlap).
* Summarize each chunk using BART.
* Summarize the chunk summaries into one final_summary.
* Attach metadata (model, article_count, processed_at).

**Output (returned to n8n):**
* File in `/data/output/summary_<request_id>.json`

**Possible Problems:**

* Input too large - maybe we will cap the number of articles / characters.
* LLM model error (out of memory, etc.).
* Unexpected characters/encodings in article text.

### **Step 6: Store & Forward (n8n)**
**Input:**
LLM summary JSON (response from FastAPI).

**Output:**
Saved summary: /data/output/summary_<request_id>.json or in a DB.
Forwarded summary to frontend backend via HTTP (optional).

**Possible problems:**
File write or DB insert fails.
Frontend backend endpoint not reachable.

---

# **4. Error and Special Case Handling**

### **Invalid JSON from LLM**

* FastAPI always returns valid JSON via Pydantic
* If `error` field exists, n8n logs and stops

### **Empty or extremely short summary**

* Try one retry
* If still empty → mark as failed

### **Input too large**

* Cap article count (e.g. max 100)
* Use only most recent subset

### **Contradictory or hallucinated content**

* Milestone 2: Optional second LLM verification pass

---

# **5. What to Save and Where**

### **Per batch (for each request_id) : Must Save (Milestone 1)**

* Final mega-summary JSON
* Request metadata
* Filters used
* `processed_at`
* Number of articles included

Stored in:
`/data/output/summary_<request_id>.json`

```json
 {
  "request_id": "...",
  "filters_used": { ... },
  "article_count": 12,
  "final_summary": "...",
  "chunk_summaries": [ ... ],
  "model": "bart-large-cnn",
  "language": "en",
  "processed_at": "...",
  "evaluation": { ... optional later ... }
}
```

### **For LLM runs (optional advanced logging): Should Save (Milestone 2)**

* Chunk summaries
* Runtime logs, runtime_ms (duration)
* LLM attempts (retry info)
* Prompt version used
* Evaluation metrics (coherence, coverage, etc.)

You can store these in:
* a log file (pipeline.log)
* or a DB table (llm_runs).

### **Invalid or failed runs**
Save failures in a seperate folder:
`/data/output/failed/summary_<request_id>.json`

Store:
* request_id
* error message
* timestamp
* filter info
So you can debug or re-run later.

### **History and Latest**
We want history, not just the latest.

The frontend can choose to display “latest”, but system should keep past summaries for:
* debugging
* evaluation
* research


---

# **6. How We Know It Worked (Status Report)**

n8n generates a small JSON or log entry like:

```json
{
  "request_id": "summary_batch_2025-11-12T15:30Z",
  "time_window": "last_24_hours",
  "article_count_input": 20,
  "article_count_used": 18,
  "summary_generated": true,
  "llm_runtime_ms": 1420,
  "errors": 0
}
```

Useful metrics:

* Articles fetched
* Articles included
* Runtime
* Any retries
* Error count

---

# **7. Manual Re-Runs / Controls**

n8n should provide:

* A **Manual Trigger** workflow with:

  * Custom time window (1h, 24h, custom))
  * Custom filters (category, keywords)
  * Custom style (neutral, formal, brief, analytic)

* Ability to:

  * Re-run last LLM merge step
  * Change prompt template
  * Override previous summaries

This is critical for debugging and demos.

---

# **8. Open Questions / Clarifications Needed**

These can be discussed with backend / crawler:

1. **How would n8n retrieve articles?**

   * HTTP endpoint?
   * Direct DB query?
   * File system read?

2. **Maximum batch size?**

   * Acceptable number of articles per request?

3. **Latency budget?**

   * Is < 5 seconds required?
   * < 10 seconds acceptable?

4. **Severity of failures**

   * Slack/email notifications?

---

