
# **Key Requirements Summary**

## **1. Categories (Mandatory)**

The system MUST operate with a fixed category set for filtering + clustering comparison:

### **Hard Categories (from crawler)**

* **News**
* **Global Politics**
* **Economics**
* **Sports**
* **Events**

### **LLM / Embedding Categories (derived)**

* LLaMA zero-shot topic labels
* Embedding-based topic modeling labels
* Used to compare vs crawler-provided categories

---

## **2. Summary Length Requirements**

### **Frontend Constraint**

* Final user-facing summary must be **≤ 1000 words**
* Applies to:

  * `/hierarchical_summary`
  * `/mega_summary`
  * `/summarize_clustered`
  * `/cluster_summary`

### **Summary Length Preset**

All summarization endpoints must support:

| Preset     | Expected Length |
| ---------- | --------------- |
| **short**  | ~50–100 words   |
| **medium** | ~150–250 words  |
| **long**   | ~300–600 words  |

---

## **3. Summarization Strategy Requirements**

### Two summarizers must be supported:

1. **Hierarchical Summarizer**

   * For individual long articles
   * Chunk → summarize → summarize partials
   * Must obey summary_length or max_word rules

2. **Mega Summarizer**

   * For **multi-article** inputs
   * Per-article mini summaries → concatenation → final summary
   * Must preserve **coverage** (represent as many articles as possible)

---

## **4. Coverage Requirements**

### The system must evaluate and report the **coverage ratio:**

```
coverage = (articles_represented_in_final_summary / total_articles) * 100
```

### Additionally:

* Coverage **must be maximized**, specially for mega summaries
* After Milestone 2:

  * Expect **60%–90%** coverage on 20–30 articles
* Coverage results must appear in the **Evaluation Report**

---

##** 5. Required Evaluation Metrics**

The evaluation suite MUST compute:

### **Quality Metrics**

* ROUGE-1 / ROUGE-2 / ROUGE-L
* BERTScore
* LLM-as-judge:

  * Faithfulness
  * Redundancy
  * Coherence
  * Consistency

### **Information Metrics**

* Token efficiency (info preserved per token)
* Compression ratio
* Coverage ratio (compulsory)

### **Entity & Topic Metrics**

* Entity retention using spaCy NER
* Topic purity per cluster
* Drift measurement of tech sources vs mainstream news

### **Performance Metrics**

* LLaMA response time
* Clustering time
* Pipeline total runtime
* GPU usage
* Memory footprint

---

## **6. Clustering Requirements**

### **Embedding Model (Mandatory)**

* Must use **MiniLM-L6-v2 (384-dim)**
* Output embeddings per article

### **Clustering Specs**

* Primary: **KMeans**
* Experimental: **HDBSCAN** (optional)
* Each cluster must include:

  ```json
  {
    "cluster_id": 3,
    "cluster_label": "Economy",
    "article_ids": [...],
    "cluster_summary": "..."
  }
  ```

### **Cluster-Based Summaries MUST:**

* Be produced before mega summaries
* Not mix unrelated topics
* Support multilingual input

---

## **7. Filtering Requirements**

### **Supported Filters (Mandatory Endpoints)**

* Time-based:

  * last 24 hours
  * last 7 days
* Category-based:

  * news, politics, economy, sports, events
* Geolocation filter
* Keyword filter (optional)
* Elastic filtering (optional exploration)

### **Behaviour**

* Filtering must occur BEFORE clustering and summarization
* When filters are applied:

  * Summary must be **≤ 500 words**
  * Faster LLaMA mode recommended

---

## **8. Multilingual Requirements**

### **Translation Pipeline**

* No preprocessing needed—crawler supplies clean articles
* German → English (summarization) → German (optional)
* Supported via:

  * MarianMT (primary)
  * NLLB (optional)

### **Multilingual Clustering**

* Embeddings must work on mixed-language inputs
* Topics must be consistent across languages

---

## **9. Architecture & Infrastructure Requirements**

### **Containerized LLaMA Inference**

* Must provide a **Dockerized LLaMA inference API**
* Must expose:

  ```
  POST /llama/generate
  ```
* Used by both:

  * n8n
  * Backend summarizer pipeline

### **Ollama Integration**

* Prefer Ollama for local inference
* Can replace FastAPI LLaMA inference (if approved)

### **Pipeline**

```
crawler → filters → embeddings → clustering → cluster summaries → mega summary → frontend
```

---

## **10. API Requirements**

Must expose:

### **Summarization Endpoints**

* `/summarize_batch`
* `/hierarchical_summary`
* `/mega_summary`
* `/summarize_clustered`
* `/cluster_summary`
* `/summarize_with_tone`

### **Filtering & Clustering Endpoints**

* `/filter_articles`
* `/cluster_articles`

### **Model & Utility Endpoints**

* `/llama/generate`
* `/health` (optional)


---

## **11. Tone Rewriting Requirements**

Must support:

* neutral
* liberal
* conservative

Tone must apply to:

* article summaries
* cluster summaries
* mega summaries

Format:

```json
{ "tone": "conservative" }
```

---

## **12. Comparison of Topics**

System must:

* Compare **crawler hard categories** with:

  * LLaMA topic modeling
  * Embedding-based cluster labels
* Report drift:

  * e.g., TechCrunch → Tech cluster vs News cluster
* Include visuals in Milestone 2 slide deck

---

## **13. Evaluation Dataset Requirement**

Must use:

* **Online source articles + online summaries**
* 10–20 manually curated gold summaries
* Store all evaluation data under:

  ```
  /data/evaluation/
  ```

---

## **14. Deterministic Summaries**

All models must produce repeatable results:

* `temperature = 0.0`
* `top_p = 1`
* `max_new_tokens` controlled
* No random sampling
