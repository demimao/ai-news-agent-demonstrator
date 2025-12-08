**LLM Team – Milestone 2**  
**Updated: 2025-12-07**

This guide explains how to **run the LLaMA backend locally** and **test the dynamic length-control-by-cluster function** using the official `src/llm_engine/test_llama_cluster_length.py` script.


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

LLaMA Model Pulled Locally:


```bash
ollama pull llama3.2:3b
```

We use LLaMA 3.2 (3B) for local CPU testing.

---

# 2.  Start the Ollama Server

Ollama must be running in the background.
In a terminal window, start the server:
```bash
ollama serve
```
Leave this window open.

---
# 3.  Environment Setup for Testing

In a second terminal window:

```bash
cd /path/to/cswspws25
source .venv/bin/activate
export PYTHONPATH=src
python -m llm_engine.test_llama_cluster_length
```