# Endpoint Formats: `/cluster_summary` and `/summarize_clustered`

## `/cluster_summary` Endpoint

### Request Format

**Endpoint**: `POST /cluster_summary`

**Request Body**:
```json
{
  "request_id": "string",
  "filters_used": {
    "time_window": "optional string",
    "category": "optional string",
    "source": "optional string"
  },
  "articles": [
    {
      "id": "string (required)",
      "title": "string (required)",
      "body": "string (required)",
      "language": "string (required, e.g., 'en')",
      "source": "string (optional)",
      "published_at": "string (optional, ISO format)"
    }
  ]
}
```

**Example Request**:
```json
{
  "request_id": "cluster_summary_001",
  "filters_used": {
    "time_window": "last_24_hours",
    "category": "news"
  },
  "articles": [
    {
      "id": "https://example.com/article1",
      "title": "Breaking News Article",
      "body": "Full article text content here...",
      "language": "en",
      "source": "Reuters",
      "published_at": "2024-01-17T10:00:00Z"
    },
    {
      "id": "https://example.com/article2",
      "title": "Another News Article",
      "body": "More article content...",
      "language": "en"
    }
  ]
}
```

**Constraints**:
- Maximum 100 articles per request
- Articles must have non-empty `title` or `body`
- All articles are assumed to be pre-filtered upstream

---

### Response Format

**Response Body**:
```json
{
  "request_id": "string",
  "summary_type": "cluster_summary",
  "cluster_count": 0,
  "clusters": [
    {
      "cluster_id": 0,
      "category": "string (one of: Global Politics, Economics, Sports, Events, General News)",
      "subcategory": "string (topic label, max 4 words)",
      "topic_summary": "string (cluster summary text)",
      "articles": [
        {
          "id": "string",
          "title": "string",
          "body": "string",
          "language": "string",
          "source": "string (optional)",
          "published_at": "string (optional)"
        }
      ],
      "article_ids": ["string"],
      "article_count": 0,
      "keywords": {
        "lda": ["string"],
        "tfidf": ["string"]
      }
    }
  ],
  "processed_at": "string (ISO 8601 datetime)"
}
```

**Example Response**:
```json
{
  "request_id": "cluster_summary_001",
  "summary_type": "cluster_summary",
  "cluster_count": 2,
  "clusters": [
    {
      "cluster_id": 0,
      "category": "Global Politics",
      "subcategory": "US Election Coverage",
      "topic_summary": "Multiple news outlets reported on the latest developments in the US presidential election. Key topics included voter turnout, campaign strategies, and polling data. The coverage highlighted both major candidates' positions on critical policy issues.",
      "articles": [
        {
          "id": "https://example.com/article1",
          "title": "Breaking News Article",
          "body": "Full article text content here...",
          "language": "en",
          "source": "Reuters",
          "published_at": "2024-01-17T10:00:00Z"
        },
        {
          "id": "https://example.com/article2",
          "title": "Another News Article",
          "body": "More article content...",
          "language": "en"
        }
      ],
      "article_ids": [
        "https://example.com/article1",
        "https://example.com/article2"
      ],
      "article_count": 2,
      "keywords": {
        "lda": ["election", "voting", "campaign", "politics", "candidates"],
        "tfidf": ["presidential", "turnout", "polling", "strategies", "policy"]
      }
    },
    {
      "cluster_id": 1,
      "category": "Economics",
      "subcategory": "Market Analysis",
      "topic_summary": "Financial markets showed mixed signals today with technology stocks rising while energy sectors declined. Analysts attributed the movements to recent economic data releases.",
      "articles": [
        {
          "id": "https://example.com/article3",
          "title": "Market Update",
          "body": "Stock market analysis...",
          "language": "en"
        }
      ],
      "article_ids": [
        "https://example.com/article3"
      ],
      "article_count": 1,
      "keywords": {
        "lda": ["market", "stocks", "financial", "analysis"],
        "tfidf": ["technology", "energy", "economic", "data"]
      }
    }
  ],
  "processed_at": "2024-01-17T18:35:52.114819"
}
```

**Response Fields**:
- `request_id`: Echo of the request ID
- `summary_type`: Always `"cluster_summary"`
- `cluster_count`: Number of clusters created
- `clusters`: Array of cluster objects, each containing:
  - `cluster_id`: Integer cluster identifier (-1 for noise)
  - `category`: One of five predefined categories
  - `subcategory`: Topic label (max 4 words)
  - `topic_summary`: Cluster summary text
  - `articles`: Full article objects
  - `article_ids`: List of article IDs (for easier access)
  - `article_count`: Number of articles in cluster
  - `keywords`: Object with `lda` and `tfidf` keyword arrays
- `processed_at`: ISO 8601 timestamp

---

## `/summarize_clustered` Endpoint

### Request Format

**Endpoint**: `POST /summarize_clustered`

**Request Body**:
```json
{
  "request_id": "string",
  "filters_used": {
    "time_window": "optional string",
    "category": "optional string",
    "source": "optional string"
  },
  "articles": [
    {
      "id": "string (required)",
      "title": "string (required)",
      "body": "string (required)",
      "language": "string (required, e.g., 'en')",
      "source": "string (optional)",
      "published_at": "string (optional, ISO format)"
    }
  ]
}
```

**Example Request**:
```json
{
  "request_id": "summarize_clustered_001",
  "filters_used": {},
  "articles": [
    {
      "id": "https://example.com/article1",
      "title": "Breaking News Article",
      "body": "Full article text content here...",
      "language": "en",
      "source": "Reuters"
    },
    {
      "id": "https://example.com/article2",
      "title": "Another News Article",
      "body": "More article content...",
      "language": "en"
    }
  ]
}
```

**Constraints**:
- Maximum 100 articles per request
- Articles must have non-empty `title` or `body`
- All articles are assumed to be pre-filtered upstream

---

### Response Format

**Response Body**:
```json
{
  "request_id": "string",
  "summary_type": "clustered_summary",
  "cluster_count": 0,
  "clusters": [
    {
      "cluster_id": 0,
      "topic_label": "string (max 4 words)",
      "category": "string (one of: Global Politics, Economics, Sports, Events, General News)",
      "topic_summary": "string (cluster summary text)",
      "article_ids": ["string"],
      "articles": [
        {
          "id": "string",
          "title": "string"
        }
      ]
    }
  ],
  "mega_summary": "string (global summary combining all cluster summaries)",
  "processed_at": "string (ISO 8601 datetime)"
}
```

**Example Response**:
```json
{
  "request_id": "summarize_clustered_001",
  "summary_type": "clustered_summary",
  "cluster_count": 2,
  "clusters": [
    {
      "cluster_id": 0,
      "topic_label": "US Election Coverage",
      "category": "Global Politics",
      "topic_summary": "Multiple news outlets reported on the latest developments in the US presidential election. Key topics included voter turnout, campaign strategies, and polling data.",
      "article_ids": [
        "https://example.com/article1",
        "https://example.com/article2"
      ],
      "articles": [
        {
          "id": "https://example.com/article1",
          "title": "Breaking News Article"
        },
        {
          "id": "https://example.com/article2",
          "title": "Another News Article"
        }
      ]
    },
    {
      "cluster_id": 1,
      "topic_label": "Market Analysis",
      "category": "Economics",
      "topic_summary": "Financial markets showed mixed signals today with technology stocks rising while energy sectors declined.",
      "article_ids": [
        "https://example.com/article3"
      ],
      "articles": [
        {
          "id": "https://example.com/article3",
          "title": "Market Update"
        }
      ]
    }
  ],
  "mega_summary": "Today's news coverage spanned multiple topics including political developments and economic updates. In politics, the US presidential election continued to dominate headlines with reports on voter turnout and campaign strategies. Meanwhile, financial markets showed mixed performance with technology sectors gaining while energy sectors declined. Analysts noted these movements reflected broader economic trends and recent data releases.",
  "processed_at": "2024-01-17T18:35:52.114819"
}
```

**Response Fields**:
- `request_id`: Echo of the request ID
- `summary_type`: Always `"clustered_summary"`
- `cluster_count`: Number of clusters created
- `clusters`: Array of cluster objects, each containing:
  - `cluster_id`: Integer cluster identifier (-1 for noise)
  - `topic_label`: Topic label (max 4 words)
  - `category`: One of five predefined categories
  - `topic_summary`: Cluster summary text
  - `article_ids`: List of article IDs
  - `articles`: Simplified article objects (id and title only)
- `mega_summary`: Global summary combining all cluster summaries
- `processed_at`: ISO 8601 timestamp

---

## Key Differences

| Feature | `/cluster_summary` | `/summarize_clustered` |
|---------|-------------------|----------------------|
| **Keywords** | ✅ Yes (LDA + TF-IDF) | ❌ No |
| **Mega Summary** | ❌ No | ✅ Yes |
| **Article Objects** | Full objects (id, title, body, etc.) | Simplified (id, title only) |
| **Use Case** | Detailed analysis with keywords | Overview with global summary |
| **Processing** | More complex (keywords extraction) | Simpler (no keywords) |

---

## Common Response Patterns

### Empty Clusters
```json
{
  "request_id": "test_001",
  "summary_type": "cluster_summary",
  "cluster_count": 0,
  "clusters": [],
  "processed_at": "2024-01-17T18:35:52.114819"
}
```

### Single Cluster
```json
{
  "request_id": "test_002",
  "summary_type": "cluster_summary",
  "cluster_count": 1,
  "clusters": [
    {
      "cluster_id": 0,
      "category": "General News",
      "subcategory": "Breaking News",
      "topic_summary": "...",
      "articles": [...],
      "article_ids": [...],
      "article_count": 5,
      "keywords": {
        "lda": [...],
        "tfidf": [...]
      }
    }
  ],
  "processed_at": "2024-01-17T18:35:52.114819"
}
```

### Noise Cluster (cluster_id: -1)
```json
{
  "cluster_id": -1,
  "category": "General News",
  "subcategory": "",
  "topic_summary": "...",
  "articles": [...],
  "article_ids": [...],
  "article_count": 1,
  "keywords": {
    "lda": [],
    "tfidf": []
  }
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "No articles provided in request"
}
```

```json
{
  "detail": "Too many articles (150). Maximum is 100."
}
```

### 500 Internal Server Error
```json
{
  "detail": "Clustering failed: <error message>"
}
```

---

## Notes

1. **Article IDs**: Both endpoints return `article_ids` arrays for easier programmatic access
2. **Categories**: Fixed set of 5 categories (cannot be customized)
3. **Topic Labels**: Maximum 4 words (configurable via underlying functions)
4. **Processing Time**: Can take 30-300 seconds depending on article count and cluster count
5. **Parallel Processing**: Clusters are processed in parallel (up to 5 concurrent)
6. **Article Summarization**: Articles are summarized individually first (prevents truncation)
