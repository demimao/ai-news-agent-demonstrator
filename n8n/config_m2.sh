#!/bin/bash
# Configuration file for SWP News Summary project (Milestone 2)

# Base directory
BASE_DIR="$HOME/SWP-News-Summary"

# Project paths
CRAWLER_PATH="${BASE_DIR}/cswspws25-WebCrawlerMain"
LLM_PATH="${BASE_DIR}/llm_m2"
DASH_PATH="${BASE_DIR}/dashboard"

# Container names
N8N_CONTAINER="n8n"
LLM_CONTAINER="llm-service"
OLLAMA_CONTAINER="ollama"

# Docker network
DOCKER_NETWORK="n8n-network"

# Ports (FIXED)
N8N_PORT="5678"
LLM_PORT="8001"
OLLAMA_PORT="11434"

# Timezone
TIMEZONE="Europe/Berlin"

# Ollama settings
OLLAMA_BASE_URL="http://${OLLAMA_CONTAINER}:${OLLAMA_PORT}"
OLLAMA_MODEL="llama3:latest"

# Export
export BASE_DIR
export CRAWLER_PATH
export LLM_PATH
export DASH_PATH

export N8N_CONTAINER
export LLM_CONTAINER
export OLLAMA_CONTAINER

export DOCKER_NETWORK

export N8N_PORT
export LLM_PORT
export OLLAMA_PORT

export TIMEZONE

export OLLAMA_BASE_URL
export OLLAMA_MODEL

