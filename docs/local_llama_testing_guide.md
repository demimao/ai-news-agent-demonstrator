# Local LLaMA Testing Guide  
**LLM Team – Milestone 2**  
**Updated: 2025-11-30**

This guide explains how to **run the LLaMA backend locally** and **test the summarization pipeline** using the official `test_llama_batch_local.py` script.

The goal is:

> **Local JSON → FastAPI → LLaMA → Mega Summary → Saved Output File**

This is the same flow that n8n/backend will use in production.

---

# 1. Prerequisites

### You need:

- Python virtual environment (`.venv`)
- Ollama installed  
  → Download: https://ollama.com
- LLaMA model pulled (3B version)

Verify Ollama:

```bash
ollama --version
```
---

# 2.  Pull the LLaMA Model

We use LLaMA 3.2 (3B) for local CPU testing:

```bash
ollama pull llama3.2:3b
```

---
# 3.  Start Ollama Server

Run:
```bash
ollama serve
```

---
# 4.  Activate Project Environment

From the project root (cswspws25):
```bash
cd cswspws25
source .venv/bin/activate
```
Set the backend to LLaMA:
```bash
export LLM_BACKEND=llama
export OLLAMA_HOST=http://localhost:11434
```
---
# 5. Start FastAPI

FastAPI must be started from inside the src/ directory:
```bash
cd src
uvicorn api.main:app --reload --port 8000
```
Keep this running in its own terminal.

---
# 6. Run the Local LLaMA Batch Test Script
Open a new terminal, activate the venv again:
```bash
cd cswspws25
source .venv/bin/activate
```
Then run the script from inside src/:
```bash
cd src
python -m llm_engine.test_llama_batch_local
```
This script will:

1. Load input file:
```bash
data/input/m2_articles_1.json
```
2. Automatically wrap it into the correct BatchRequest format
(no need to manually edit JSON)

3. Send it to the FastAPI endpoint /summarize_batch

4. Print the LLaMA-generated final summary to the terminal

5. Save the full output JSON to:
```bash
data/output/summary_m2_articles_1_llama.json
```