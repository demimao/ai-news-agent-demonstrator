flowchart TD

    Crawler([News Crawler; Clean EN/DE JSON Articles]) --> API

    API([FastAPI / Ollama; LLM Processing Service])

    API --> FilterAPI
    API --> ClusterEngine
    API --> Summarizer

    FilterAPI([Filtering API; Time / Category / Keyword / Geo])
    ClusterEngine([Clustering Engine; SBERT → KMeans/HDBSCAN])
    Summarizer([Summarization Engine (LLaMA-3); short / medium / long<br>tone: neutral/liberal/conservative])

    ClusterEngine --> ClusterSummary([Cluster-Level Summaries])
    Summarizer --> MiniSummaries([Mini Summaries per Article])
    MiniSummaries --> MegaSummary([Mega Summary Builder, mini → mega aggregation])

    MegaSummary --> Eval([Evaluation Suite; ROUGE, BERTScore, Coverage Ratio, Faithfulness, Redundancy, Entity Retention, LLM-as-Judge])

    Eval --> Frontend([Frontend / n8n; 1000 words limit])
