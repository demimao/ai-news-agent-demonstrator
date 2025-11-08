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

---

## 3. LLM Pipeline Output Format (LLM to Backend/Frontend








