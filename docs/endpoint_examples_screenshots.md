# Endpoint Request/Response Examples for Screenshots

This document contains real request/response examples using the sample articles from `data/input/sample_for_screenshots.json`.

**Sample Articles:**
- article_001: UK asylum policy (German)
- article_002: German pension reform (German)
- article_003: German military service (German)
- article_004: Holocaust/Nazi history (German)
- article_005: US military/Venezuela (German)
- article_006: UK economy (English)

---

## Example 1: `/summarize_with_style_plain` - Styling a Cluster Summary

### Scenario
We have a cluster summary from articles about UK asylum policy and economy (from `/cluster_summary` or `/cluster_articles_n8n`). We want to style it with journalistic writing style, bullet points format, and institutional tone.

**Note:** This endpoint accepts a `summary` string directly (cluster or mega summary), not articles.

### Request

```json
{
  "request_id": "style_req_001",
  "summary": "The UK government has announced major asylum policy reforms aimed at reducing illegal migration. Home Secretary Shabana Mahmood plans to tighten asylum rules, requiring refugees to wait 20 years before applying for permanent settlement, compared to the current 5 years. Refugee status will be reviewed every 2.5 years, and those whose home countries become safe will be required to return. The policy is inspired by Denmark's strict asylum system. Meanwhile, the UK economy showed strong growth in the third quarter, expanding by 0.5%, exceeding expectations. The services sector performed well while manufacturing remained stable.",
  "writing_style": "journalistic",
  "output_format": "bullet_points",
  "institutional": true,
  "article_ids": ["article_001", "article_006"]
}
```

### Response

```json
{
  "request_id": "style_req_001",
  "styled_summary": "- The UK government has unveiled significant asylum policy reforms targeting illegal migration reduction. Home Secretary Shabana Mahmood announced that refugees must wait 20 years before applying for permanent settlement, an increase from the current 5-year requirement.\n- Refugee status will undergo regular reviews every 2.5 years, with individuals from countries deemed safe required to return. The policy mirrors Denmark's stringent asylum approach.\n- Separately, the UK economy demonstrated robust third-quarter growth, expanding by 0.5% and surpassing economic forecasts. The services sector showed strong performance, while manufacturing output remained stable.",
  "writing_style": "journalistic",
  "output_format": "bullet_points",
  "institutional": true,
  "article_ids": ["article_001", "article_006"],
  "processed_at": "2025-01-15T14:30:00Z"
}
```

---

## Example 2: `/summarize_with_style_plain` - Styling a Mega Summary

### Scenario
We have a mega summary covering multiple clusters (German politics and international military). We want to style it with executive writing style and sections format.

### Request

```json
{
  "request_id": "style_req_002",
  "summary": "German Chancellor Friedrich Merz has defended the government's pension reform package, offering a compromise to the Young Union. The reform maintains the 48% pension floor until 2031, with plans for fundamental reform after 2032. Meanwhile, Germany has introduced mandatory military screening for all young men starting with the 2008 cohort, while keeping military service voluntary. The government aims to address personnel shortages in the Bundeswehr through voluntary recruitment with financial incentives. On the international front, the US aircraft carrier USS Gerald R. Ford has arrived in the Caribbean as part of anti-drug operations, though Venezuela views the military presence as a threat. The US has conducted multiple strikes against alleged drug smuggling boats, resulting in dozens of casualties.",
  "writing_style": "executive",
  "output_format": "sections",
  "institutional": false,
  "article_ids": ["article_002", "article_003", "article_005"]
}
```

### Response

```json
{
  "request_id": "style_req_002",
  "styled_summary": "**German Domestic Policy**\n\nChancellor Friedrich Merz has addressed concerns over the pension reform package, proposing a compromise to the Young Union. The current legislation maintains a 48% pension floor through 2031, with commitments to comprehensive reform beginning in 2032. The government has also implemented mandatory military screening for all young men from the 2008 cohort onward, while preserving voluntary military service. This approach targets Bundeswehr personnel gaps through incentivized voluntary recruitment.\n\n**International Military Developments**\n\nThe USS Gerald R. Ford aircraft carrier has deployed to the Caribbean region as part of US anti-drug operations. Venezuela has characterized this military presence as threatening. US forces have executed multiple strikes against suspected drug smuggling vessels, resulting in significant casualties.",
  "writing_style": "executive",
  "output_format": "sections",
  "institutional": false,
  "article_ids": ["article_002", "article_003", "article_005"],
  "processed_at": "2025-01-15T14:35:00Z"
}
```

---

## Example 3: `/keywords` - Extracting Keywords from Cluster Summary

### Scenario
We have a cluster summary about German domestic politics and want to extract both LDA and TF-IDF keywords.

### Request

```json
{
  "request_id": "keywords_req_001",
  "summary": "German Chancellor Friedrich Merz has defended the government's pension reform package, offering a compromise to the Young Union. The reform maintains the 48% pension floor until 2031, with plans for fundamental reform after 2032. Meanwhile, Germany has introduced mandatory military screening for all young men starting with the 2008 cohort, while keeping military service voluntary. The government aims to address personnel shortages in the Bundeswehr through voluntary recruitment with financial incentives.",
  "extract_lda": true,
  "extract_tfidf": true,
  "num_topics": 3,
  "words_per_topic": 3,
  "top_k": 5,
  "article_ids": ["article_002", "article_003"]
}
```

### Response

```json
{
  "request_id": "keywords_req_001",
  "lda_keywords": ["pension reform government", "military service screening", "merz union compromise"],
  "tfidf_keywords": ["merz", "pension", "military", "reform", "union"],
  "article_ids": ["article_002", "article_003"],
  "processed_at": "2025-01-15T14:40:00Z"
}
```

---

## Example 4: `/topic_label` - Generating Topic Label

### Scenario
We have a cluster summary and want to generate a concise topic label.

### Request

```json
{
  "request_id": "topic_req_001",
  "summary": "The UK government has announced major asylum policy reforms aimed at reducing illegal migration. Home Secretary Shabana Mahmood plans to tighten asylum rules, requiring refugees to wait 20 years before applying for permanent settlement.",
  "max_words": 4,
  "article_ids": ["article_001"]
}
```

### Response

```json
{
  "request_id": "topic_req_001",
  "topic_label": "UK Asylum Policy Reform",
  "article_ids": ["article_001"],
  "summary_length": 156,
  "max_words": 4,
  "processed_at": "2025-01-15T14:45:00Z"
}
```

---

## Example 5: `/category_label` - Assigning Category

### Scenario
We have a cluster summary and want to assign it to one of the predefined categories.

### Request

```json
{
  "request_id": "category_req_001",
  "summary": "German Chancellor Friedrich Merz has defended the government's pension reform package, offering a compromise to the Young Union. The reform maintains the 48% pension floor until 2031, with plans for fundamental reform after 2032.",
  "article_count": 1,
  "article_ids": ["article_002"],
  "use_lda": true,
  "lda_keywords": ["pension reform government", "merz union compromise"]
}
```

### Response

```json
{
  "request_id": "category_req_001",
  "category": "Economics",
  "article_ids": ["article_002"],
  "article_count": 1,
  "summary_length": 187,
  "used_lda": true,
  "is_noise_cluster": false,
  "processed_at": "2025-01-15T14:50:00Z"
}
```

---

## Example 6: `/cluster_articles_n8n` - Clustering Articles

### Scenario
We want to cluster the sample articles and get cluster assignments with centroids.

### Request

```json
{
  "request_id": "cluster_req_001",
  "articles": [
    {
      "id": "article_001",
      "title": "Großbritannien will Asylregeln drastisch verschärfen: „Das könnte zu einer Art Wettlauf nach unten führen\"",
      "body": "Die britische Labour-Regierung will im Kampf gegen irreguläre Migration durchgreifen...",
      "language": "de"
    },
    {
      "id": "article_002",
      "title": "In kurzfristig anberaumtem Interview: Merz verteidigt Rentenpaket – und geht auf Junge Union zu",
      "body": "Der Bundeskanzler steht wegen des geplanten Rentenpakets in der Kritik...",
      "language": "de"
    },
    {
      "id": "article_003",
      "title": "Bereitschaft zum Wehrdienst gering: Klare Mehrheit steht hinter verpflichtender Musterung aller jungen Männer",
      "body": "Die Regierung hat sich auf ein Modell verständigt, um mehr Personal für die Bundeswehr zu gewinnen...",
      "language": "de"
    },
    {
      "id": "article_004",
      "title": "Kritik vom Internationalen Auschwitz Komitee: Versteigerung von Dokumenten von NS-Opfern abgesagt",
      "body": "Die Auktion sollte \"System des Terrors, Vol. II\" heißen...",
      "language": "de"
    },
    {
      "id": "article_005",
      "title": "Kampf gegen Drogen oder Drohgebärde?: US-Flugzeugträger in der Karibik angekommen",
      "body": "Das größte Kriegsschiff der Welt ist in der Karibik angekommen...",
      "language": "de"
    },
    {
      "id": "article_006",
      "title": "UK economy grows faster than expected in third quarter",
      "body": "The UK economy expanded by 0.5% in the third quarter...",
      "language": "en"
    }
  ],
  "min_cluster_size": 2,
  "method": "hdbscan"
}
```

### Response

```json
{
  "request_id": "cluster_req_001",
  "total_articles": 6,
  "total_clusters": 3,
  "clusters": [
    {
      "cluster_id": 0,
      "article_ids": ["article_001", "article_006"],
      "article_count": 2,
      "centroid_embedding": [0.123, -0.456, 0.789, -0.234, 0.567, ...]
    },
    {
      "cluster_id": 1,
      "article_ids": ["article_002", "article_003"],
      "article_count": 2,
      "centroid_embedding": [-0.345, 0.678, -0.123, 0.456, -0.789, ...]
    },
    {
      "cluster_id": 2,
      "article_ids": ["article_004", "article_005"],
      "article_count": 2,
      "centroid_embedding": [0.234, -0.567, 0.345, -0.678, 0.123, ...]
    }
  ],
  "processed_at": "2025-01-15T15:00:00Z"
}
```

**Note:** The `centroid_embedding` arrays shown above are truncated for readability. In reality, they contain 384 float values (one per dimension).

---

## Example 7: `/evaluate/cluster` - Evaluating Cluster Summary

### Scenario
We want to evaluate a cluster summary using all 3 LLM judges.

### Request

```json
{
  "request_id": "eval_req_001",
  "cluster_summary": "The UK government has announced major asylum policy reforms aimed at reducing illegal migration. Home Secretary Shabana Mahmood plans to tighten asylum rules, requiring refugees to wait 20 years before applying for permanent settlement, compared to the current 5 years.",
  "source_articles": [
    "The UK government has announced major asylum policy reforms aimed at reducing illegal migration. Home Secretary Shabana Mahmood plans to tighten asylum rules, requiring refugees to wait 20 years before applying for permanent settlement.",
    "The UK economy expanded by 0.5% in the third quarter according to new data from the Office for National Statistics. This growth exceeded economists' expectations of 0.3%."
  ],
  "drop_fallbacks": true,
  "cluster_id": "cluster_0",
  "category": "Global Politics",
  "article_ids": ["article_001", "article_006"]
}
```

### Response

```json
{
  "request_id": "eval_req_001",
  "status": "success",
  "num_judges_used": 3,
  "scores": {
    "coherence": 4.33,
    "consistency": 4.67,
    "relevance": 4.00,
    "fluency": 4.50
  },
  "individual_results": [
    {
      "model": "qwen",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 5,
        "relevance": 4,
        "fluency": 5
      }
    },
    {
      "model": "mistral",
      "status": "success",
      "scores": {
        "coherence": 5,
        "consistency": 4,
        "relevance": 4,
        "fluency": 4
      }
    },
    {
      "model": "gemma",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 5,
        "relevance": 4,
        "fluency": 5
      }
    }
  ],
  "error_reasons": null,
  "article_ids": ["article_001", "article_006"],
  "processed_at": "2025-01-15T15:05:00Z"
}
```

---

## Example 8: `/evaluate/mega` - Evaluating Mega Summary

### Scenario
We want to evaluate a mega summary covering multiple clusters.

### Request

```json
{
  "request_id": "eval_mega_req_001",
  "mega_summary": "This briefing covers major developments in UK policy and German domestic affairs. The UK government has announced significant asylum reforms requiring refugees to wait 20 years for permanent settlement, while the economy showed strong growth. In Germany, Chancellor Merz defended pension reforms and the government introduced mandatory military screening for young men.",
  "cluster_summaries": {
    "cluster_0": "The UK government has announced major asylum policy reforms aimed at reducing illegal migration.",
    "cluster_1": "German Chancellor Friedrich Merz has defended the government's pension reform package."
  },
  "drop_fallbacks": true,
  "cluster_article_ids": {
    "cluster_0": ["article_001", "article_006"],
    "cluster_1": ["article_002", "article_003"]
  }
}
```

### Response

```json
{
  "request_id": "eval_mega_req_001",
  "status": "success",
  "num_judges_used": 3,
  "scores": {
    "coherence": 4.17,
    "consistency": 4.33,
    "relevance": 4.50,
    "fluency": 4.33
  },
  "individual_results": [
    {
      "model": "qwen",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 4,
        "relevance": 5,
        "fluency": 4
      }
    },
    {
      "model": "mistral",
      "status": "success",
      "scores": {
        "coherence": 4,
        "consistency": 5,
        "relevance": 4,
        "fluency": 5
      }
    },
    {
      "model": "gemma",
      "status": "success",
      "scores": {
        "coherence": 5,
        "consistency": 4,
        "relevance": 5,
        "fluency": 4
      }
    }
  ],
  "error_reasons": null,
  "cluster_article_ids": {
    "cluster_0": ["article_001", "article_006"],
    "cluster_1": ["article_002", "article_003"]
  },
  "processed_at": "2025-01-15T15:10:00Z"
}
```

---

## Notes

- All summaries shown are examples and may differ from actual LLM outputs
- Centroid embeddings are truncated (actual length: 384 floats)
- Timestamps are examples
- Article IDs correspond to `data/input/sample_for_screenshots.json`
- Categories are from the fixed set: Global Politics, Economics, Sports, Events, General News
