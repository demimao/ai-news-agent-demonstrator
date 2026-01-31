#!/bin/bash

# LLM Service Setup Script - Separate containers with localhost redirect

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

# Load configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/config.sh"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║         LLM SERVICE + OLLAMA SETUP                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if LLM directory exists
if [ ! -d "$LLM_PATH" ]; then
    echo -e "${RED}✗ LLM directory not found: $LLM_PATH${NC}"
    exit 1
fi

# Verify directory structure
echo " Checking LLM directory structure..."
if [ ! -f "$LLM_PATH/requirements.txt" ]; then
    echo -e "${RED}✗ requirements.txt not found${NC}"
    exit 1
fi

if [ ! -f "$LLM_PATH/src/api/main.py" ]; then
    echo -e "${RED}✗ src/api/main.py not found${NC}"
    exit 1
fi

echo -e "${GREEN}✓ LLM directory structure OK${NC}"
echo ""

# Create data directories
echo " Creating data directories..."
mkdir -p "${LLM_PATH}/data/successes"
mkdir -p "${LLM_PATH}/data/errors"
mkdir -p "${LLM_PATH}/data/nltk_data"
echo -e "${GREEN}✓ Data directories created${NC}"
echo ""

# Ensure network exists
echo " Ensuring Docker network exists..."
docker network create ${DOCKER_NETWORK} 2>/dev/null || echo "  (network already exists)"
echo ""

# =============================================================================
# OLLAMA SETUP
# =============================================================================

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                 SETTING UP OLLAMA                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo " Cleaning up old Ollama container..."
docker stop ${OLLAMA_CONTAINER} 2>/dev/null || true
docker rm ${OLLAMA_CONTAINER} 2>/dev/null || true
echo ""

echo " Pulling Ollama image..."
docker pull ollama/ollama:latest
echo ""

echo " Creating Ollama container..."
docker run -d --name ${OLLAMA_CONTAINER} \
    --network ${DOCKER_NETWORK} \
    -p ${OLLAMA_PORT}:11434 \
    -v ~/.ollama:/root/.ollama \
    --restart unless-stopped \
    ollama/ollama:latest

echo " Waiting for Ollama..."
sleep 5

if ! docker ps | grep -q "${OLLAMA_CONTAINER}"; then
    echo -e "${RED}✗ Ollama failed to start${NC}"
    docker logs ${OLLAMA_CONTAINER} --tail 50
    exit 1
fi

echo -e "${GREEN}✓ Ollama running${NC}"
echo ""

echo " Pulling model: ${OLLAMA_MODEL}"
docker exec ${OLLAMA_CONTAINER} ollama pull ${OLLAMA_MODEL} || true
echo -e "${GREEN}✓ Model ready${NC}"
echo ""

# Get Ollama IP for localhost redirect
OLLAMA_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ${OLLAMA_CONTAINER})
echo " Ollama IP: ${OLLAMA_IP}"
echo ""

# =============================================================================
# LLM BACKEND SETUP
# =============================================================================

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                 SETTING UP LLM BACKEND                     ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo " Cleaning up old LLM container..."
docker stop ${LLM_CONTAINER} 2>/dev/null || true
docker rm ${LLM_CONTAINER} 2>/dev/null || true
echo ""

echo " Creating LLM service container..."
echo "  - Using python:3.10-slim image"
echo "  - Redirecting localhost:11434 → ${OLLAMA_IP}:11434"
echo ""

docker run -d --name ${LLM_CONTAINER} \
    --network ${DOCKER_NETWORK} \
    --add-host=localhost:${OLLAMA_IP} \
    -p ${LLM_PORT}:${LLM_PORT} \
    -v "${LLM_PATH}:/app" \
    --restart unless-stopped \
    -e PYTHONPATH=/app/src:/app \
    -e CUDA_VISIBLE_DEVICES="" \
    -e OLLAMA_BASE_URL="http://localhost:11434" \
    -e OLLAMA_MODEL="${OLLAMA_MODEL}" \
    -e NLTK_DATA=/app/data/nltk_data \
    python:3.10-slim \
    bash -c "
        cd /app && \
        echo 'Installing packages...' && \
        pip install --quiet --break-system-packages -r /app/requirements.txt && \
        echo 'Downloading NLTK data...' && \
        python -c \"import nltk; nltk.download('stopwords'); nltk.download('punkt'); print('NLTK data ready')\" && \
        echo 'Starting FastAPI server...' && \
        exec python -m uvicorn src.api.main:app --host 0.0.0.0 --port ${LLM_PORT} --log-level info
    "

echo " Waiting for LLM service..."
sleep 10

if ! docker ps | grep -q "${LLM_CONTAINER}"; then
    echo -e "${RED}✗ LLM service failed to start${NC}"
    echo ""
    echo "Container logs:"
    docker logs ${LLM_CONTAINER} --tail 100
    exit 1
fi

echo -e "${GREEN}✓ LLM service running${NC}"
echo ""

# Test services
echo " Testing services..."
sleep 3

if curl -s http://localhost:${LLM_PORT}/docs > /dev/null 2>&1; then
    echo -e "${GREEN}✓ LLM API accessible${NC}"
else
    echo -e "${YELLOW}⚠ LLM API still initializing${NC}"
fi

if curl -s http://localhost:${OLLAMA_PORT}/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Ollama accessible${NC}"
else
    echo -e "${YELLOW}⚠ Ollama still initializing${NC}"
fi

# Summary
clear
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                   SETUP COMPLETE!                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}   LLM BACKEND + OLLAMA${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "   LLM Container: ${LLM_CONTAINER}"
echo "   LLM API: http://localhost:${LLM_PORT}"
echo "   Swagger: http://localhost:${LLM_PORT}/docs"
echo ""
echo "   Ollama Container: ${OLLAMA_CONTAINER}"
echo "   Ollama IP: ${OLLAMA_IP}"
echo "   Ollama API: http://localhost:${OLLAMA_PORT}"
echo "   Model: ${OLLAMA_MODEL}"
echo ""
echo "   🔧 Inside LLM container:"
echo "      localhost:11434 redirects to → ${OLLAMA_IP}:11434 (Ollama)"
echo ""

echo "  ✓ From n8n (use container name):"
echo "    http://${LLM_CONTAINER}:${LLM_PORT}/summarize_batch"
echo ""

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}   USEFUL COMMANDS${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "  LLM logs:      docker logs -f ${LLM_CONTAINER}"
echo "  Ollama logs:   docker logs -f ${OLLAMA_CONTAINER}"
echo "  Restart both:  docker restart ${OLLAMA_CONTAINER} ${LLM_CONTAINER}"
echo ""
echo "  Test Ollama from LLM container:"
echo "    docker exec ${LLM_CONTAINER} curl -s http://localhost:11434/api/tags"
echo ""
echo -e "${GREEN}✓ Setup complete!${NC}"
echo ""
