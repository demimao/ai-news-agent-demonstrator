flowchart TD

    Crawler([News Crawler<br>Clean EN/DE JSON Articles]) --> API

    API([FastAPI / Ollama<br>LLM Processing Service])

    API --> FilterAPI
    API --> ClusterEngine
    API --> Summarizer

    FilterAPI([Filtering API<br>Time / Category / Keyword / Geo])
    ClusterEngine([Clustering Engine<br>SBERT → KMeans/HDBSCAN])
    Summarizer([Summarization Engine (LLaMA-3)<br>short / medium / long<br>tone: neutral/liberal/conservative])

    ClusterEngine --> ClusterSummary([Cluster-Level Summaries])
    Summarizer --> MiniSummaries([Mini Summaries per Article])
    MiniSummaries --> MegaSummary([Mega Summary Builder<br>mini → mega aggregation])

    MegaSummary --> Eval([Evaluation Suite<br>ROUGE, BERTScore, Coverage Ratio,<br>Faithfulness, Redundancy,<br>Entity Retention, LLM-as-Judge])

    Eval --> Frontend([Frontend / n8n<br>1000 words limit])
