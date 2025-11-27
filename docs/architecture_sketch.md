                          ┌──────────────────────────────┐
                          │        News Crawler          │
                          │ (Clean EN/DE Articles JSON)  │
                          └───────────────┬──────────────┘
                                          │
                                          ▼
                      ┌──────────────────────────────────────┐
                      │            FastAPI / Ollama          │
                      │        (LLM Processing Service)       │
                      └───────────────────┬───────────────────┘
                                          │
 ┌────────────────────────────────────────┼───────────────────────────────────────────────┐
 │                                        │                                               │
 ▼                                        ▼                                               ▼
┌──────────────────┐        ┌────────────────────────┐                        ┌────────────────────┐
│  Filtering API   │        │    Clustering Engine   │                        │   Summarization    │
│ time/category/   │        │ SBERT embeddings →     │                        │  LLaMA Summarizer  │
│ keyword/geo      │        │ KMeans/HDBSCAN topics  │                        │ short/med/long     │
└───────┬──────────┘        └───────────┬────────────┘                        │ tone_styles        │
        │                                │                                     └─────────┬────────┘
        │                                │                                               │
        │                                ▼                                               ▼
        │                   ┌─────────────────────────────┐                 ┌────────────────────────┐
        │                   │  Cluster-Level Summaries    │                 │  Mega-Summary Builder  │
        │                   │  (per topic summarization)  │                 │ mini → mega pipeline   │
        │                   └───────────────┬─────────────┘                 └────────────┬──────────┘
        │                                    │                                         │
        └────────────────────────────────────┼─────────────────────────────────────────┘
                                             ▼
                              ┌────────────────────────────────────┐
                              │      Evaluation Suite (M2)         │
                              │ ROUGE, BERTScore, Coverage Ratio   │
                              │ Token efficiency, Faithfulness     │
                              │ LLaMA-as-Judge, Entity Retention   │
                              └───────────────────┬────────────────┘
                                                  │
                                                  ▼
                                ┌────────────────────────────────┐
                                │   Frontend / n8n Integration   │
                                │   (≤ 1000 words per request)   │
                                └────────────────────────────────┘
