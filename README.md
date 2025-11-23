# SWP News Summary Pipeline

Automated news aggregation, summarization, and visualization system using n8n, web crawlers, and LLM-powered summarization.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Workflow Setup](#workflow-setup)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

This project creates an end-to-end pipeline that:
1. **Crawls** news articles from multiple sources (BBC, NY Times, Fox News, Guardian, NBC, Yahoo Finance)
2. **Summarizes** each article individually using LLM (BART model for Milestone 1)
3. **Generates** mega-summaries grouped by news source
4. **Visualizes** results in an interactive HTML dashboard

### Key Features (Milestone 1)

-  Automated news collection every 2 hours
-  AI-powered summarization using Facebook's BART model
-  Source-specific mega summaries (if ..._bysource workflow used)
-  Interactive web dashboard with source filtering
-  Dockerized architecture for easy deployment

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    n8n Container                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Crawler    │→│ LLM Summary  │→│ Mega Summary │ │
│  │   Workflow   │  │   Workflow   │  │   Workflow   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│         ↓                 ↓                  ↓          │
└─────────┼─────────────────┼──────────────────┼─────────┘
          ↓                 ↓                  ↓
    ┌─────────┐      ┌─────────────┐    ┌──────────┐
    │Crawler  │      │ LLM Service │    │Dashboard │
    │ Python  │      │  Container  │    │   HTML   │
    └─────────┘      └─────────────┘    └──────────┘
```

**Components:**
- **n8n**: Workflow orchestration and automation
- **Web Crawler**: Python-based news article scraper
- **LLM Service**: FastAPI + PyTorch + BART for summarization
- **Dashboard**: Interactive HTML visualization

---

## 📦 Prerequisites

### Required Software

- **Docker Desktop** (or Docker Engine + Docker Compose)
  - Version 20.10 or higher
  - [Download Docker Desktop](https://www.docker.com/products/docker-desktop)
  
- **Git**
  - For cloning repositories
  - [Download Git](https://git-scm.com/downloads)

- **System Requirements**
  - **RAM**: Minimum 8GB (16GB recommended for LLM)
  - **Disk Space**: ~5GB free space
    - PyTorch: ~2GB
    - BART model: ~1.6GB
    - n8n + dependencies: ~500MB
  - **OS**: macOS, Linux, or Windows with WSL2

### Recommended

- Terminal with bash support
- Basic familiarity with Docker and command line

---

## 🚀 Installation

### Step 1: Clone Repositories

```bash
# Navigate to your desired installation directory
cd ~/Desktop  # or wherever you want to install

# Clone the main repository (n8n-pipeline branch)
git clone -b n8n-pipeline https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git SWP-News-Summary
cd SWP-News-Summary

# Clone the web crawler (into same directory)
git clone -b WebCrawlerMain https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git cswspws25-WebCrawlerMain

# Clone the LLM pipeline (into same directory)
git clone -b llm-pipeline https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git cswspws25-llm-pipeline
```

**Expected Directory Structure:**
```
SWP-News-Summary/                    # Main project (n8n-pipeline branch)
├── dashboard/                       # Dashboard files
├── Milestone 1/                     # Workflow files
├── Milestone 2/                     # Workflow files
├── config.sh                        # Configuration file
├── setup_n8n_ultimate.sh           # Setup script
├── README.md                        # This file
├── cswspws25-WebCrawlerMain/       # Web crawler branch
│   └── main.py
└── cswspws25-llm-pipeline/         # LLM pipeline branch
    ├── src/
    └── data/
```

---

## ⚙️ Configuration

### Step 2: Edit Configuration

Edit `config.sh` to match your installation path:

```bash
nano config.sh  # or use your preferred editor
```

**Update the BASE_DIR:**
```bash
# Change this line to your actual installation path
BASE_DIR="$HOME/Desktop/SWP-News-Summary"
```

**Configuration Variables:**
- `BASE_DIR`: Main project directory
- `CRAWLER_PATH`: Path to web crawler (auto-set)
- `LLM_PATH`: Path to LLM service (auto-set)
- `DASH_PATH`: Path to dashboard files (auto-set)
- `N8N_PORT`: n8n web interface port (default: 5678)
- `LLM_PORT`: LLM API port (default: 8001)
- `TIMEZONE`: System timezone (default: Europe/Berlin)

**Save and exit** (Ctrl+X, then Y, then Enter in nano)

---

## 🔧 Setup

### Step 3: Run Setup Script

Make the setup script executable and run it:

```bash
chmod +x setup_n8n_ultimate.sh
./setup_n8n_ultimate.sh
```

**Setup Options:**
```
1) n8n only (with crawler)       - Quick setup for testing workflows
2) LLM service only               - Only LLM container
3) Both n8n and LLM (full setup) - Complete installation (recommended)
```

**Choose option 3** for full installation.

### What Happens During Setup:

1. **n8n Container Setup** (~2 minutes)
   - Pulls n8n Docker image
   - Creates container with mounted volumes
   - Installs Python and crawler dependencies
   - Sets up virtual environment

2. **LLM Service Setup** (~5-10 minutes)
   - Creates Python 3.10 container
   - Downloads PyTorch (~2GB)
   - Downloads BART model (~1.6GB)
   - Starts FastAPI server on port 8001

3. **Network Configuration**
   - Creates Docker network
   - Connects both containers

### ⏳ Wait for LLM Setup

The LLM service downloads large files in the background. **Wait 5-10 minutes** before proceeding.

**Check progress:**
```bash
docker logs -f llm-service
```

**Wait for this message:**
```
Model downloaded! Starting server...
INFO:     Application startup complete.
```

Press **Ctrl+C** to exit logs.

**Test LLM API:**
```bash
# Test if LLM is ready
curl http://localhost:8001/docs

# Should return HTML with API documentation
```

---

## 📋 Workflow Setup

### Step 4: Import Workflows into n8n

1. **Open n8n:**
   ```
   http://localhost:5678
   ```

2. **Create Account** (first time only)
   - Email: your-email@example.com
   - Password: (your choice)

3. **Import Workflows:**

   Navigate to **Workflows** → **Import from File**

   Import these files **for end to end pipeline**:

   **From `Milestone 1/` folder:**
   ```
   M1 News Pipeline.json
   ```
   or   

    ```
   M1 News Pipeline_bysource.json
   ```

   **From `Milestone 2/` folder:** (doesn't have end-to-end pipeline yet)
   ```
   NewsCrawler RSS v2.json.

   ```
You can also check the workflows one-by-one from the folders for reference.
4. **Activate Workflows:**
   
   Click each workflow and toggle **Active** switch to enable automatic execution.


---

## 🎮 Usage

### Running the Pipeline

#### Automatic (Scheduled)

The pipeline runs **every 2 hours** automatically once activated.

#### Manual Trigger

1. Open **Your Pipeline** in n8n
2. Click **Test workflow** button
3. Watch the execution:
   ```
   🗑️ Cleanup Old Files
       ↓
   1️⃣ Run Crawler (fetches articles)
       ↓
   2️⃣ Trigger LLM Summarization (processes each article)
       ↓
   3️⃣ Trigger Mega Summary (creates source summaries)
       ↓
   ✅ Pipeline Complete
   ```

### Viewing Results

#### Dashboard

**Open dashboard:**
```
http://localhost:5678/webhook/json-view
```
or

```
http://localhost:5678/webhook/json-view-source

```
Depending on which mega summary workflow you used.

**Features:**
- 📊 **Mega Summaries*: Combined summaries
- 📰 **Individual Articles**: All articles
- 📱 **Responsive Design**: Works on mobile and desktop

#### Data Files

**Success logs:**
```bash
# Individual summaries
ls cswspws25-llm-pipeline/data/successes/success_*.json

# Mega summaries
ls cswspws25-llm-pipeline/data/successes/success_mega_*.json
```

**Error logs:**
```bash
ls cswspws25-llm-pipeline/data/errors/
```

---

## 📁 Project Structure

```
SWP-News-Summary/
│
├── config.sh                          # Configuration file
├── setup_n8n_ultimate.sh             # Setup script
├── README.md                          # This file
│
├── dashboard/                         # Dashboard files
│   └── render_html.py                # HTML generator
│   └── render_bysource_html.py                # HTML generator
│
├── Milestone 1/                       # Initial workflows
│   ├── M1 News Pipeline.json         # End-to-end pipeline
│
├── Milestone 2/                       # Advanced workflows
│   ├── NewsCrawler RSS v2.json       # RSS-based crawler workflow
│
├── cswspws25-WebCrawlerMain/         # Web crawler (separate branch)
│   ├── main.py                       # Main crawler script
│   ├── ...
│   └── articles.json                 # Output file
│
└── cswspws25-llm-pipeline/           # LLM service (separate branch)
    ├── src/
    │   └── api/
    │       └── main.py               # FastAPI server
    ├── data/
    │   ├── successes/                # Summary outputs
    │   └── errors/                   # Error logs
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

- **Model**: Facebook BART-large-CNN
- **Size**: ~1.6GB
- **Purpose**: Extractive + abstractive summarization
- **Performance**: CPU-optimized (no GPU required)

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