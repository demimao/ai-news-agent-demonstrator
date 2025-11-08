# Data Interface — LLM Processing Pipeline

This document defines the **data exchange format** between the **News Crawler Team** (data providers) and the **LLM Processing Pipeline** (content summarization and transformation).

It ensures both systems can exchange news articles seamlessly via JSON or API-based integration.

---

## 1. Overview

The crawler team will deliver structured news article data in a standardized JSON format.  
This serves as the **input** to the LLM Processing Pipeline.

The LLM pipeline will then output processed data (summaries, style-transformed text, etc.) in a similar JSON structure, adding its own results and metadata.

---

## 2. Expected Input Format (Crawler to LLM Pipeline)

Each article must be represented as a JSON object with the following fields:

| Field | Type | Description |
|-------|------|--------------|
| `id` | string | Unique identifier for the article. |
| `source` | string | News source name (e.g., “BBC”, “Reuters”). |
| `url` | string | Original article URL. |
| `title` | string | Headline text. |
| `body` | string | Full raw text of the article. |
| `language` | string | Two-letter code (“en”, “de”). |
| `published_at` | string (ISO 8601) | Publication timestamp. |
| `retrieved_at` | string (ISO 8601) | When the crawler fetched it. |
| `category` | string | Optional (e.g., “politics”, “sports”). |
| `author` | string | Optional. |
| `meta` | object | Optional metadata such as sentiment, tags, word count. |


### Example

```json
{
  "id": "BBC-20251031-001",
  "source": "BBC",
  "url": "https://bbc.com/news/economy",
  "title": "UK economy grows faster than expected",
  "body": "The UK economy expanded by 0.5% in the third quarter...",
  "language": "en",
  "published_at": "2025-10-31T07:00:00Z",
  "retrieved_at": "2025-10-31T07:05:00Z",
  "meta": { "word_count": 420 }
}
```

## 3. LLM Pipeline Output Format (LLM to Backend/Frontend)
After processing, the LLM pipeline will output an extended JSON structure containing summarization and transformation results.

| Field | Type | Description |
|-------|------|--------------|
| `id` | string | Matches input article ID|
| `title` | string | Original article title, preserved for display and evaluation. |
| `source` | string | Original source name (optional). |
| `summary` | string | Condensed summary text. |
| `summary` | string | Condensed Summary text |
| `style version` | string | Indicates applied tone (e.g., “neutral”, “formal”, “journalistic”). |
| `sentiment` | string | Optional sentiment label (e.g., “positive”, “neutral”, “negative”). |
| `language` | string | Language of the output text. |
| `processed at` | string (ISO 8601)| Processing completion timestamp |

### Example

```json
{
  "id": "BBC-20251031-001",
  "title": "UK economy grows faster than expected",
  "source": "BBC",
  "summary": "The UK economy grew by 0.5% in Q3, surpassing forecasts and signaling stronger performance.",
  "style_version": "neutral",
  "sentiment": "positive",
  "language": "en",
  "processed_at": "2025-11-08T14:25:00Z"
}
```

## Data Transfer Mechanism / Integration

To enable parallel development and ensure smooth future integration between the News Crawler and the LLM Processing Pipeline, the following staged approach to data transfer is proposed.

**Phase 1 – Development:**
The LLM team will use local JSON file exchange (/data/input/ and /data/output/ directories) for testing and validating the pipeline independently of the crawler’s progress.

**Phase 2 – Integration:**
Once the crawler module is ready, data will be sent via a REST API call to the FastAPI endpoint (/summarize).
This allows direct, real-time exchange of article data and ensures compatibility between both systems.

**Phase 3 – Full System Orchestration:**
The final integrated version will be coordinated through n8n, where both the crawler and LLM modules will run as part of a shared workflow.
This setup provides automated scheduling, execution logging, and traceability across the entire system.

This phased strategy allows each team to work in parallel, minimizes dependency delays, and results in a flexible, scalable integration path.










