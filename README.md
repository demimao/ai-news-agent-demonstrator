# SWP News Summary – n8n & Bundle Setup

Automated news aggregation, clustering, summarization, categorization, and visualization system using **n8n**, **OpenSearch**, a **crawler API**, **LLM service**, and a **Streamlit dashboard**.

This README reflects the **current M3 setup** and the **bundle-based data restore** flow.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation & Base Layout](#installation--base-layout)
- [Bundle-Based Setup (`bundle_data_setup.sh`)](#bundle-based-setup-bundle_data_setupsh)
- [Services & Ports](#services--ports)
- [Workflows & Documentation](#workflows--documentation)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

The current system (Milestone 3) provides an end‑to‑end pipeline that:

1. **Crawls** news articles from many sources via a Python **crawler API**.
2. **Indexes** them into OpenSearch (`articles` index).
3. **Clusters** articles incrementally using an LLM + **KNN-based** merge/create logic.
4. **Generates** per‑cluster summaries, topic labels, and keywords.
5. **Categorizes** clusters into semantic categories (e.g. Politics, Tech).
6. **Builds** **mega summaries** per category.
7. **Serves** summaries via:
   - Webhook endpoints (cluster summaries, styling),
   - A Streamlit dashboard on top of OpenSearch.

Most of this logic lives in **n8n M3 workflows** (see [Workflows & Documentation](#workflows--documentation)).

---

## 🏗️ Architecture

```
+------------------------------------------------------------------+
|                       Docker Network                             |
|------------------------------------------------------------------|
|                                                                  |
|  [Crawler] ─────▶ [n8n] ─────▶ [llm-service] ─────▶ [Ollama]   |
|                     │                                            |
|                     │                                            |
|                     ├────────────▶ [Dashboard]                   |
|                     │                 │                          |
|                     │                 ▼                          |
|                     └────────────▶ [OpenSearch]                  |
|                                                                  |
+------------------------------------------------------------------+

```
- **OpenSearch**: main data store (`articles`, `clusters`, `cluster_summaries`,
  `article_summaries`, `mega_summaries`, `llm_batch`, …).
- **n8n**: orchestrates the **M3 workflows** (crawler, clustering, categorization, mega summaries, webhooks).  
  All data from crawler and LLM is **written to OpenSearch by n8n** – those services never talk to OpenSearch directly.
- **crawler‑api**: Python service providing per‑source endpoints (CNN, Guardian, FAZ, NTV, …), called **only by n8n**.
- **llm‑service**: FastAPI server exposing endpoints like `/cluster_create`, `/cluster_summarize`, `/topic_label`, `/keyword_extract`, `/mega_summarize`, `/summary_style`, `/translate_cluster_summary`.  
  It is called **only by n8n**, and it is the only component that talks to Ollama.
- **Ollama**: separate container hosting models (e.g. `llama3.2:3b`); **llm‑service⇄Ollama** communication only.
- **dashboard**: Streamlit frontend that **only talks to n8n and OpenSearch** (for data and actions), never directly to crawler or LLM/Ollama.

---

## 📦 Prerequisites

### Required Software

- **Docker Desktop** (or Docker Engine + Docker Compose)
  - Version 20.10 or higher
- **Git**
  - For cloning this repository

### Recommended System

- **RAM**: 16GB recommended (8GB minimum)
- **Disk**: 10GB+ free (OpenSearch, images, models)
- **OS**: macOS, Linux, or Windows with WSL2
- Terminal with `bash` support

The current LLM stack runs via **Ollama**, with the active model configured by `OLLAMA_MODEL` in `docker/llm-service/config.sh` and pulled by `setup-llm-service.sh` (see `n8n/docs/ollama-optimization-trials.md` for tuning details and recommended model settings).

---

## 🚀 Installation & Base Layout

Clone the main repository:

```bash
cd "${HOME}"
git clone https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git SWP-News-Summary
cd SWP-News-Summary
```

The current stack expects:

- Project root: `~/SWP-News-Summary`
- n8n code and scripts: `~/SWP-News-Summary/n8n`
- OpenSearch stack: `~/SWP-News-Summary/opensearch`
- Frontend dashboard: `~/SWP-News-Summary/frontend`
- LLM stack : `~/SWP-News-Summary/cswspws25-m3-final`
- Crawler : `~/SWP-News-Summary/cswspws25-WebCrawlerMain`


The easiest way to bring up a full stack from prepared backups is:

- `n8n/bundle_data_setup.sh` (see next section).

Legacy scripts like `setup_n8n_ultimate.sh` and the old Milestone 1/2 workflows are kept for reference but are **not the primary entry point** for the current M3 pipeline.

---

## 🧱 Bundle-Based Setup (`bundle_data_setup.sh`)

**Script:** `n8n/bundle_data_setup.sh`  
**Purpose:** Set up networks/volumes, restore n8n/OpenSearch data from backups, and start all containers 
**Safety:** backs up **existing** n8n data and asks before overwriting OpenSearch volume.

### What It Does

In order:

1. **Checks Docker**
   - Fails fast if the Docker daemon is not running.

2. **Ensures infrastructure**
   - Creates Docker networks:
     - `opensearch_internal_net`
     - `n8n-network`
   - Ensures OpenSearch volume:
     - `opensearch-data`

3. **Restores n8n data**
   - If `n8n/n8n-backup/` exists:
     - Backs up current `~/.n8n` as `~/.n8n_backup_YYYYMMDD-HHMMSS`
     - Copies `n8n-backup/` into `~/.n8n`
   - Else if `n8n/bundle/n8n-data.tar.gz` exists:
     - Backs up current `~/.n8n` as above
     - Extracts the tarball into `~/.n8n` with `--strip-components=1`
   - Else:
     - Skips n8n restore and leaves current data in place.

4. **Optionally restores OpenSearch volume**
   - If `n8n/bundle/opensearch-data.tar.gz` exists:
     - Prompts: **“Restore OpenSearch data from bundle into opensearch-data volume?”**
     - On **yes**: wipes the volume and untars into `/data` (busybox container).
     - On **no**: keeps existing OpenSearch data.

5. **Optionally starts all services**
   - Prompts: **“Start containers (OpenSearch, n8n, LLM, crawler, dashboard) now?”**
   - On **yes**, it:
     - Starts the **OpenSearch** stack via `opensearch/docker-compose.yml`.
     - Runs `opensearch/scripts/restore_indices.sh` to ensure indices (e.g. `clusters`, `articles`, etc.) exist.
     - Runs `n8n/docker/n8n/setup_n8n.sh`.
     - Runs `n8n/docker/llm-service/setup-llm-service.sh`.
     - Runs `n8n/docker/crawler/setup-crawler-service.sh`.
     - Runs `n8n/docker/streamlit-frontend/setup-frontend-service.sh`.

### DRY-RUN Mode

You can preview everything **without making changes**:

```bash
cd ~/SWP-News-Summary/n8n
DRY_RUN=true ./bundle_data_setup.sh
```

Real run:

```bash
./bundle_data_setup.sh
```

### After a Successful Run

- OpenSearch containers running and reachable on `opensearch_internal_net`.
- n8n container running with M3 workflows already present in `~/.n8n`.
- llm‑service container running with its API exposed.
- crawler‑api and Streamlit dashboard containers running and on the right networks.

---

## 🌐 Services & Ports

After `bundle_data_setup.sh` (or the individual setup scripts), you typically have:

- **n8n**: `http://localhost:5678` (require user account)
- **llm‑service**: `http://localhost:8001`
- **OpenSearch HTTP**: `https://localhost:9200` (may require auth)
- **Dashboard (Streamlit)**: `http://localhost:8501`

> Inside Docker networks, containers talk to each other via hostnames like
> `opensearch:9200`, `llm-service:8001`, `crawler-api:8000`, `n8n:5678`.

---

## 📚 Workflows & Documentation

Detailed n8n workflow docs live under:

- `n8n/workflows/docs/`

Start with:

- `M3_Workflows_Overview.md` – high-level overview of all M3 workflows.

Then dive into the specific pieces:

- `M3_News_Crawler.md` – news ingestion into `articles`.
- `M3_Incremental_Clustering_KNN.md` – incremental clustering with KNN. (legacy)
- `M3_Clustering_Summary_Label.md` – clustering + summary + label pipeline. (extended version -Incremental)
- `M3_Cluster_Summary_And_Label.md` – sub-workflow for cluster summaries + labels + keywords.
- `M3_Category_Mapping_For_Clusters.md` – per-cluster category assignment.
- `M3_Categorize_Clusters_Workflow_Technical_Overview.md` – full categorization + mega summaries.
- `M3_Mega_Summary_Workflow.md` / `M3_Mega_Summary_Sub_Workflow.md` – category-level mega summaries.
- `M3_Webhook_Cluster_Summary.md` – public cluster summary webhook.
- `M3_Summary_Style_Workflow.md` – styling endpoint for summaries.
- `M3_Translation_Workflow.md` – translation of summaries and labels.

Because the `.n8n` directory is restored from backup, all these workflows should already
exist in the n8n UI – **no manual import necessary** in the typical bundle-based setup. If not workflows can be found under n8n/workflows/n8n json

---

## 📁 Project Structure

Simplified layout for the current M3 setup:

```text
SWP-News-Summary/
│
├── n8n/
│   ├── bundle/
│   │   ├── n8n-data.tar.gz # could be also downloaded directly from drive
│   │   └── opensearch-data.tar.gz
│   ├── bundle_data_setup.sh
│   ├── complete_setup.sh                 # Legacy setup
│   ├── docker/
│   │   ├── n8n/setup_n8n.sh
│   │   ├── llm-service/setup-llm-service.sh
│   │   ├── crawler/setup-crawler-service.sh
│   │   └── streamlit-frontend/setup-frontend-service.sh
│   ├── docs/
│   │   ├── ollama-optimization-trials.md         # Test Results
│   ├── workflows/
│   │   ├── n8n json/                     # Exported workflows
│   │   └── docs/                         # M3_* docs
│   └── README.md                         # This file
│
├── opensearch/
│   ├── docker-compose.yml
│   └── scripts/restore_indices.sh
│
├── frontend/                             # Streamlit dashboard
│   └── ...
├── cswspws25-WebCrawlerMain/         # Web crawler (separate branch)
│   ├── main.py                       # Main crawler script
│   ├── NBC
│   └── ...
│
└── cswspws25-m3-final/           # LLM service (separate branch)
    ├── src/
    │   └── api/
    │       └── main.py               # FastAPI server
    └── ...
```

---

## 🛠️ Troubleshooting

### Common Issues

#### 1. "Cannot connect to Docker daemon"

**Problem:** Docker is not running

**Solution:**
```bash
# Start Docker Desktop
# Or on Linux:
sudo systemctl start docker
```

#### 2. "Port 5678 already in use"

**Problem:** Another service is using n8n's port

**Solution:**
```bash
# Stop conflicting service or change port in config.sh
# Then re-run setup
```

#### 3. "LLM API returns 502 Bad Gateway"

**Problem:** LLM service is still downloading models

**Solution:**
```bash
# Check if download is complete
docker logs -f llm-service

# Wait for "Application startup complete"
```

#### 4. "Crawler workflow fails"

**Problem:** Python dependencies not installed

**Solution:**
```bash
# Reinstall crawler dependencies
docker exec n8n /home/node/crawler-venv/bin/pip install \
  requests beautifulsoup4 feedparser newspaper4k lxml lxml-html-clean
```

#### 5. "No articles found"

**Problem:** News sources may be blocking requests

**Solution:**
- Check crawler logs in n8n execution
- Verify internet connection
- Some sources may require headers/user agents (check crawler config)

#### 6. "Dashboard shows empty"

**Problem:** No summary files generated yet

**Solution:**
- Run the pipeline manually first
- Check `/data/successes/` for files
- Verify LLM service is running

### Viewing Logs

```bash
# n8n logs
docker logs -f n8n

# LLM service logs
docker logs -f llm-service

# Both services
docker logs -f n8n & docker logs -f llm-service
```

### Restart Services

```bash
# Restart n8n
docker restart n8n

# Restart LLM
docker restart llm-service

# Restart both
docker restart n8n llm-service
```

### Complete Reset

```bash
# Stop and remove containers
docker stop n8n llm-service
docker rm n8n llm-service

# Remove data (WARNING: Deletes all summaries)
rm -rf cswspws25-llm-pipeline/data/successes/*
rm -rf cswspws25-llm-pipeline/data/errors/*

# Re-run setup
./setup_n8n_ultimate.sh
```

---

## 📚 Additional Information

### News Sources

The crawler collects articles from:
- 📰 BBC
- 📰 New York Times  
- 📰 Fox News
- 📰 The Guardian
- 📰 NBC News
- 📰 Yahoo Finance

### LLM Model

- **Runtime**: Ollama (running in a dedicated container)
- **Model selection**: Controlled via `OLLAMA_MODEL` in `docker/llm-service/config.sh` (default is currently `llama3.2:3b`, see `n8n/docs/ollama-optimization-trials.md` for tuning history)
- **Purpose**: Extractive + abstractive summarization, translation, labeling, and keyword extraction
- **Performance**: CPU‑only in Docker on macOS (no GPU/Neural Engine access), so throughput depends heavily on your CPU cores and the chosen model size

### Ports

- **5678**: n8n web interface
- **8001**: LLM API service

### Docker Volumes

- `~/.n8n`: n8n data persistence
- `CRAWLER_PATH:/crawler`: Crawler code
- `LLM_PATH:/llm`: LLM service code
- `DASH_PATH:/dashboard`: Dashboard files

---

## 🔗 Useful Commands

### Container Management

```bash
# Start services
docker start n8n
docker start llm-service

# Stop services
docker stop n8n
docker stop llm-service

# View running containers
docker ps

# View all containers
docker ps -a
```

### Accessing Containers

```bash
# Access n8n shell
docker exec -it n8n /bin/sh

# Access LLM shell
docker exec -it llm-service /bin/bash

# Run crawler manually
docker exec n8n /home/node/crawler-venv/bin/python /crawler/main.py
```

### Testing APIs

```bash
# Test LLM health
curl http://localhost:8001/docs

# Test n8n
curl http://localhost:5678

# Test dashboard
curl http://localhost:5678/webhook/json-view
```

---

## 📧 Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review Docker logs
3. Verify configuration in `config.sh`
4. Ensure all prerequisites are met

---

## 📄 License


---

## 👥 Contributors


---

**Last Updated**: November 2025

**Version**: 1.0.0