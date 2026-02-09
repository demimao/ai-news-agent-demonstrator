#!/bin/bash

# n8n + LLM Setup - FIXED VERSION with OPTIONS
# Choose what to setup: n8n only, LLM only, or both

set -e

# Load configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
#  Milestone 2: use config_m2.sh
source "${SCRIPT_DIR}/config_m2.sh"

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

clear
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║       N8N + OLLAMA (M2 BACKEND) - SETUP WITH OPTIONS       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo " Base directory: ${BASE_DIR}"
echo ""

CONTAINER_NAME="${N8N_CONTAINER}"

# Ask what to setup
echo "What would you like to setup?"
echo ""
echo "  1) n8n only"
echo "  2) LLM backend only (FastAPI) + Ollama"
echo "  3) Both n8n and LLM backend (full setup)"
echo ""
read -p "Choose option (1-3) [default: 3]: " SETUP_CHOICE
SETUP_CHOICE=${SETUP_CHOICE:-3}
echo ""

case $SETUP_CHOICE in
    1)
        SETUP_N8N=true
        SETUP_LLM=false
        echo " Will setup: n8n + crawler only"
        ;;
    2)
        SETUP_N8N=false
        SETUP_LLM=true
        echo " Will setup: LLM backend + Ollama only"
        ;;
    3)
        SETUP_N8N=true
        SETUP_LLM=true
        echo " Will setup: Both n8n and LLM backend + Ollama"
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 0
fi
echo ""

# =============================================================================
# NETWORK SETUP (create early so containers can join)
# =============================================================================

if [ "$SETUP_N8N" = true ] || [ "$SETUP_LLM" = true ]; then
    echo " Creating Docker network..."
    docker network create ${DOCKER_NETWORK} 2>/dev/null || echo "  (network already exists)"
    echo ""
fi

# =============================================================================
# N8N SETUP
# =============================================================================

if [ "$SETUP_N8N" = true ]; then
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║                 SETTING UP N8N                             ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""

    # Clean up n8n
    echo " Cleaning up old n8n container..."
    docker stop $CONTAINER_NAME 2>/dev/null || true
    docker rm $CONTAINER_NAME 2>/dev/null || true
    echo ""

    echo " Pulling n8n image..."
    IMAGE="n8nio/n8n:latest"
    docker pull $IMAGE

    echo ""
    echo " Creating n8n container..."
    docker run -d --name $CONTAINER_NAME \
        --network ${DOCKER_NETWORK} \
        -p ${N8N_PORT}:5678 \
        -v ~/.n8n:/home/node/.n8n \
        -v "${CRAWLER_PATH}:/crawler:rw" \
        -v "${LLM_PATH}:/llm:rw" \
        -v "${DASH_PATH}:/dashboard:rw" \
        -e GENERIC_TIMEZONE=${TIMEZONE} \
        -e OLLAMA_BASE_URL="${OLLAMA_BASE_URL}" \
        -e OLLAMA_MODEL="${OLLAMA_MODEL}" \
        -e NODES_EXCLUDE='[]' \
        --restart unless-stopped \
        $IMAGE

    echo " Waiting for n8n..."
    sleep 8

    if ! docker ps | grep -q "$CONTAINER_NAME"; then
        echo -e "${RED} n8n container failed to start${NC}"
        docker logs $CONTAINER_NAME --tail 30
        exit 1
    fi

    echo -e "${GREEN} n8n running${NC}"
    echo ""
    echo " Connecting n8n to opensearch_internal_net..."
    if docker network inspect opensearch_internal_net >/dev/null 2>&1; then
       docker network connect opensearch_internal_net $CONTAINER_NAME 2>/dev/null || true
    else
       echo "Network opensearch_internal_net not found, skipping"
    fi
    echo " Testing OpenSearch DNS from n8n..."
    docker exec -it "$CONTAINER_NAME" sh -lc 'getent hosts opensearch && echo " opensearch resolvable" || echo " opensearch not resolvable"'

    # Connect to network
    echo " Connecting n8n to network..."
    docker network connect ${DOCKER_NETWORK} ${N8N_CONTAINER} 2>/dev/null || echo "  (already connected)"
    echo ""
fi

# =============================================================================
# OLLAMA SETUP  (NEW)
# =============================================================================

if [ "$SETUP_LLM" = true ]; then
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
        echo -e "${RED} Ollama container failed to start${NC}"
        docker logs ${OLLAMA_CONTAINER} --tail 50
        exit 1
    fi

    echo -e "${GREEN} Ollama running${NC}"
    echo ""

    echo " Connecting Ollama to network..."
    docker network connect ${DOCKER_NETWORK} ${OLLAMA_CONTAINER} 2>/dev/null || echo "  (already connected)"
    echo ""

    echo " Pulling model in Ollama (first time may take a while): ${OLLAMA_MODEL}"
    docker exec ${OLLAMA_CONTAINER} ollama pull ${OLLAMA_MODEL} || true
    echo -e "${GREEN} Model ready (or already exists)${NC}"
    echo ""
    
    echo " Creating model aliases for YAML-fixed names..."

    # Alias: llama3.2:3b → llama3:latest
    docker exec -i ${OLLAMA_CONTAINER} sh -lc "printf 'FROM llama3:latest\n' > /tmp/Modelfile_3b && ollama create llama3.2:3b -f /tmp/Modelfile_3b || true"


    # Alias: llama3.1:8b → llama3:latest
    docker exec -i ${OLLAMA_CONTAINER} sh -lc "printf 'FROM llama3:latest\n' > /tmp/Modelfile_8b && ollama create llama3.1:8b -f /tmp/Modelfile_8b || true"

    echo " Aliases ready: llama3.2:3b and llama3.1:8b"



# =============================================================================
# LLM BACKEND SETUP (REPLACES BART/PYTORCH DOWNLOADER)
# =============================================================================

    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║                 SETTING UP LLM BACKEND                     ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""

    # Clean up LLM backend
    echo " Cleaning up old LLM container..."
    docker stop ${LLM_CONTAINER} 2>/dev/null || true
    docker rm ${LLM_CONTAINER} 2>/dev/null || true
    echo ""

    # Create data directories in LLM project (keep original behavior)
    echo " Creating LLM data directories..."
    mkdir -p "${LLM_PATH}/data/successes"
    mkdir -p "${LLM_PATH}/data/errors"
    echo -e "${GREEN}✓ Data directories created${NC}"
    echo ""

    echo " Creating separate LLM backend container..."
    echo "  Installing requirements.txt and starting FastAPI..."
    echo ""

    docker run -d --name ${LLM_CONTAINER} \
        --network ${DOCKER_NETWORK} \
        -p ${LLM_PORT}:${LLM_PORT} \
        -v "${LLM_PATH}:/app" \
        --restart unless-stopped \
        -e PYTHONPATH=/app/src:/app \
        -e CUDA_VISIBLE_DEVICES="" \
        -e OLLAMA_BASE_URL="${OLLAMA_BASE_URL}" \
        -e OLLAMA_MODEL="${OLLAMA_MODEL}" \
        -e NLTK_DATA=/app/data/nltk_data \
        python:3.10-slim \
        bash -c "
            cd /app
            echo 'Installing packages...'
            pip install --quiet -r /app/requirements.txt

            echo 'Downloading NLTK data...'
            python -c \"import nltk; nltk.download('stopwords'); nltk.download('punkt'); print('NLTK data ready')\"

            echo 'Starting server...'
            exec python -m uvicorn src.api.main:app --host 0.0.0.0 --port ${LLM_PORT} --log-level info
        "

    echo " Waiting for LLM backend..."
    sleep 8

    if ! docker ps | grep -q "${LLM_CONTAINER}"; then
        echo -e "${RED} LLM backend failed to start${NC}"
        docker logs ${LLM_CONTAINER} --tail 80
        exit 1
    fi

    echo -e "${GREEN} LLM backend running${NC}"
    echo ""

    echo " Connecting LLM backend to network..."
    docker network connect ${DOCKER_NETWORK} ${LLM_CONTAINER} 2>/dev/null || echo "  (already connected)"
    echo ""
fi

# =============================================================================
# COMPLETION SUMMARY
# =============================================================================

clear
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                   SETUP COMPLETE!                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

if [ "$SETUP_N8N" = true ]; then
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}   N8N SETUP${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "   Container: ${N8N_CONTAINER}"
    echo "   n8n UI: http://localhost:${N8N_PORT}"
    echo ""
fi

if [ "$SETUP_LLM" = true ]; then
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}   LLM BACKEND + OLLAMA SETUP${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "   LLM Backend Container: ${LLM_CONTAINER}"
    echo "   LLM Backend API (host): http://localhost:${LLM_PORT}"
    echo "   Swagger Docs:          http://localhost:${LLM_PORT}/docs"
    echo ""
    echo "   Ollama Container: ${OLLAMA_CONTAINER}"
    echo "   Ollama API (host): http://localhost:${OLLAMA_PORT}"
    echo "   Ollama API (docker): ${OLLAMA_BASE_URL}"
    echo "   Model: ${OLLAMA_MODEL}"
    echo ""

    echo "  In n8n HTTP Request node (via docker network):"
    echo "    URL: http://${LLM_CONTAINER}:${LLM_PORT}/summarize_batch"
    echo "    OR : http://${LLM_CONTAINER}:${LLM_PORT}/cluster_summary"
    echo "    OR : http://${LLM_CONTAINER}:${LLM_PORT}/summarize_clustered"
    echo "    Method: POST"
    echo ""

    echo "  Test Ollama:"
    echo "    curl http://localhost:${OLLAMA_PORT}/api/tags"
    echo ""
    echo "   Data directories:"
    echo "    Success logs: ${LLM_PATH}/data/successes/"
    echo "    Error logs:   ${LLM_PATH}/data/errors/"
    echo ""
fi

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}   USEFUL COMMANDS${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
if [ "$SETUP_N8N" = true ]; then
    echo "  Start n8n:     docker start ${N8N_CONTAINER}"
    echo "  Stop n8n:      docker stop ${N8N_CONTAINER}"
    echo "  n8n logs:      docker logs -f ${N8N_CONTAINER}"
    echo ""
fi
if [ "$SETUP_LLM" = true ]; then
    echo "  Start LLM:     docker start ${LLM_CONTAINER}"
    echo "  Stop LLM:      docker stop ${LLM_CONTAINER}"
    echo "  LLM logs:      docker logs -f ${LLM_CONTAINER}"
    echo ""
    echo "  Start Ollama:  docker start ${OLLAMA_CONTAINER}"
    echo "  Stop Ollama:   docker stop ${OLLAMA_CONTAINER}"
    echo "  Ollama logs:   docker logs -f ${OLLAMA_CONTAINER}"
    echo ""
fi
if [ "$SETUP_N8N" = true ] && [ "$SETUP_LLM" = true ]; then
    echo "  (Optional) Start both:    docker start ${N8N_CONTAINER} ${LLM_CONTAINER} ${OLLAMA_CONTAINER}"
    echo "  (Optional) Stop both:     docker stop  ${N8N_CONTAINER} ${LLM_CONTAINER} ${OLLAMA_CONTAINER}"
    echo ""
fi
echo -e "${GREEN} Setup complete! ${NC}"
echo ""

