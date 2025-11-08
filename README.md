## LLM Processing Pipeline

## Description
The *LLM Processing Pipeline* is a modular component of the **LLM-Based News Agent**
It receives cleaned news data (title, body, metadata) from the **Crawler/Ingestion group**, processes it using open-source **Large Language Models (LLMs)**, implements summarization and stylistic transformation modules.

<!-- To do: After full system integration, add summary on how the pipeline connescts with the crawler, evaluation and frontend modules.-->
---

## Features
- **Input Integration** via JSON or REST API
- **Preprocessing** with `spaCy`, `BeautifulSoup4`, and `langdetect`
- **Automatic Translation** using `MarianMT`
- **Summarization & Style Transfer** using `LLaMA 3` (via Hugging Face Transformers)
- **Structured Output** in standardized JSON format
- **Evaluation Support** with `ROUGE`, `BLEU`, and `BERTScore`
- **n8n Integration** for workflow automation
- **Local Deployment** using FastAPI + Docker

## Installation
- Python 3.10 or higher  
- Virtual environment recommended (`venv`)
- Docker (for deployment)
- Git

### Steps
```bash
# 1. Clone the repository
git clone https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the API
cd src
uvicorn api.main:app --reload
```

Access API docs → http://127.0.0.1:8000/docs

## Example Input
```bash
{
  "id": "BBC-20251108-001",
  "title": "UK economy grows faster than expected",
  "body": "The UK economy expanded by 0.5% in the third quarter...",
  "language": "en"
}
```

## Example Output
```bash
{
  "id": "BBC-20251108-001",
  "title": "UK economy grows faster than expected",
  "summary": "The UK economy grew by 0.5% in Q3, surpassing forecasts and signaling stronger performance.",
  "style_version": "neutral",
  "language": "en",
  "processed_at": "2025-11-08T14:25:00Z"
}
```
## Architecture Overview
```bash
Crawler → Preprocessing → LLM Engine → Postprocessing → Output JSON
               │                 │
               ├── spaCy         ├── HuggingFace Transformers
               ├── BeautifulSoup └── LLaMA 3 Model
```
<!-- TODO: Add an updated architecture diagram here-->

## Project Structure
```bash
llm-news-agent/
├── docs/                  # Documentation & data interface definitions
├── data/                  # Local test input/output JSONs
├── src/
│   ├── api/               # FastAPI service endpoints
│   ├── preprocessing/     # Cleaning & translation modules
│   ├── llm_engine/        # Summarization, style transfer
│   └── postprocessing/    # Merging and formatting
├── requirements.txt
└── README.md
```

## Roadmap
- Integrate live data from crawler. Local LLM summarization integrated in n8n workflow
- Functional integration of LLM pipeline with frontend interface
- Add multilingual evaluation metrics. English and German support implemented
- Evaluation metrics applied
- Initial system performance and quality report prepared.
- Containerize with Docker Compose

## Contributing
- Create feature branches for new modules.
- Maintain consistent style and naming.
- Document any new endpoints in /docs.
- Run local tests before submitting merge requests.

## Authors and acknowledgment
LLM Processing Pipeline Group
Part of the Semantic Technologies Project - LLM News-Based Agent

- Sub-Project Lead: Abisola Ajuwon
- Collaborators: Zhixin Mao, Theresia Palser, Florian Nguyen

## License

## Project Status
Active Development. Core modules are functional. Integration testing in progress.
