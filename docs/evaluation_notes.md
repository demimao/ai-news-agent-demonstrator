---

## Some Notes on Evaluation Suggestions
**1. Coherence (LLM-as-a-judge)**
A secondary LLM (local or cloud) rates the summary based on:
- flow
- clarity
- readability
- logical connections
- Prompt-based scoring (0–1).

**2. Coverage**
Computed by comparing:
- extracted keywords from the article batch
- extracted keywords from the summary
Methods:
- TF-IDF
- RAKE
- KeyBERT
- spaCy noun-chunk extraction

**3. Faithfulness**
LLM compares:
- claims in the summary
- vs extracted facts from the articles
Scored 0–1 for factual accuracy.

**4. Redundancy**
Using cosine similarity between:
- each sentence in the summary
If similarity > 0.9 → marked as redundant.

**5. Compression Ratio**
`compression_ratio = len(summary_tokens) / len(all_article_tokens)`
Target range: 0.05 – 0.25, depending on desired conciseness.

**6. Entity Retention**
NER extraction (spaCy):
- Persons
- Organizations
- Locations
`entities_in_summary / entities_in_articles`

*7. Keyword Retention*
Similar to coverage:
`keywords_in_summary / top_keywords_in_articles`

| Milestone      | Evaluation Features                                                    |
| -------------- | ---------------------------------------------------------------------- |
| **1 (Nov 26)** | None required. Optional: compression ratio + redundancy.               |
| **2 (Jan 14)** | LLM-as-a-judge, coverage, entity retention, redundancy.                |
| **3 (Feb 11)** | Full evaluation suite + proper scoring dashboard + performance report. |

```
"""
Evaluation module for batch summarization.

Implements reference-free quality metrics:
- coherence (LLM-based)
- coverage (keywords)
- faithfulness (LLM-based)
- redundancy (sentence similarity)
- compression ratio
- entity & keyword retention
"""

def compute_compression_ratio(article_tokens, summary_tokens):
    return len(summary_tokens) / len(article_tokens)

def compute_redundancy(summary_sentences, threshold=0.9):
    # compute sentence embeddings and cosine similarity
    pass

def extract_entities(text):
    # use spaCy NER
    pass

def compute_entity_retention(article_entities, summary_entities):
    if len(article_entities) == 0:
        return 1.0
    return len(summary_entities) / len(article_entities)

def evaluate_summary(articles, final_summary):
    # return dictionary with all evaluation metrics
    return {
        "coherence_score": None,
        "coverage_score": None,
        "faithfulness_score": None,
        "redundancy_score": None,
        "compression_ratio": None,
        "entity_retention": None,
        "keyword_retention": None
    }
```

Notes
- You will implement evaluation progressively, starting with the easiest metrics (compression, redundancy).
- LLM-as-a-judge evaluation can run using OpenAI, LLaMA via Ollama, or smaller local models.
- The evaluation section ensures transparency and traceability for the client.

