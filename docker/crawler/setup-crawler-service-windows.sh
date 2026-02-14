#!/bin/bash

# Crawler API Setup (Windows-friendly variant)
# This script is intended to be used on Windows hosts (Git Bash / WSL)
# together with Docker Desktop. It mirrors setup-crawler-service.sh but:
#   - prefers configuration from docker/n8n/config_m2.sh when available
#   - ensures the Docker network exists before starting the container

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  CRAWLER API SETUP (WINDOWS)               ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# ---------------------------------------------------------------------------
# Configuration (try to reuse n8n config if present)
# ---------------------------------------------------------------------------

BASE_DIR="$HOME/SWP-News-Summary"
CRAWLER_CONTAINER="crawler-api"
CRAWLER_PORT="8003"
INTERNAL_PORT="8000"
DOCKER_NETWORK="n8n-network"

N8N_CONFIG_DIR="$BASE_DIR/n8n/docker/n8n"
N8N_CONFIG_FILE="$N8N_CONFIG_DIR/config_m2.sh"

if [ -f "$N8N_CONFIG_FILE" ]; then
    echo -e "${GREEN}✓ Using n8n config from:${NC} $N8N_CONFIG_FILE"
    # shellcheck disable=SC1090
    source "$N8N_CONFIG_FILE"
    # config_m2.sh defines CRAWLER_PATH and DOCKER_NETWORK (and others)
    if [ -n "$CRAWLER_PATH" ]; then
        echo -e "${GREEN}✓ CRAWLER_PATH from config:${NC} $CRAWLER_PATH"
    fi
    if [ -n "$DOCKER_NETWORK" ]; then
        echo -e "${GREEN}✓ DOCKER_NETWORK from config:${NC} $DOCKER_NETWORK"
    fi
fi

# Fallback if CRAWLER_PATH is still not set
if [ -z "$CRAWLER_PATH" ]; then
    CRAWLER_PATH="${BASE_DIR}/cswspws25-WebCrawlerMain"
fi

echo -e "${YELLOW}→ Using crawler path:${NC} $CRAWLER_PATH"
echo -e "${YELLOW}→ Docker network:${NC}  $DOCKER_NETWORK"
echo ""

# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

if ! docker info >/dev/null 2>&1; then
    echo -e "${RED}✗ Docker daemon is not running${NC}"
    echo "  Please start Docker Desktop and try again."
    exit 1
fi

if [ ! -d "${CRAWLER_PATH}" ]; then
    echo -e "${RED}✗ Crawler directory not found:${NC} ${CRAWLER_PATH}"
    echo "  Expected to contain 'main.py'."
    exit 1
fi

if [ ! -f "${CRAWLER_PATH}/main.py" ]; then
    echo -e "${RED}✗ main.py not found in:${NC} ${CRAWLER_PATH}"
    exit 1
fi

echo -e "${GREEN}✓ Crawler code directory looks OK${NC}"
echo ""

# Ensure network exists (important when running on Windows / Docker Desktop)
echo -e "${YELLOW}→ Ensuring Docker network exists...${NC}"
if ! docker network ls --format "{{.Name}}" | grep -q "^${DOCKER_NETWORK}\$"; then
    docker network create "${DOCKER_NETWORK}" >/dev/null
    echo -e "${GREEN}✓ Created network:${NC} ${DOCKER_NETWORK}"
else
    echo -e "${GREEN}✓ Network already exists:${NC} ${DOCKER_NETWORK}"
fi
echo ""

# ---------------------------------------------------------------------------
# Container setup
# ---------------------------------------------------------------------------

echo -e "${YELLOW}→ Cleaning up old crawler container...${NC}"
docker stop "${CRAWLER_CONTAINER}" 2>/dev/null || true
docker rm "${CRAWLER_CONTAINER}" 2>/dev/null || true
echo ""

# Avoid -w /crawler so MSYS/Git Bash does not rewrite it to e.g. C:/Program Files/Git/crawler; use cd /crawler inside the container instead.
echo -e "${YELLOW}→ Creating crawler container...${NC}"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' docker run -d \
  --name "${CRAWLER_CONTAINER}" \
  --network "${DOCKER_NETWORK}" \
  -p "${CRAWLER_PORT}:${INTERNAL_PORT}" \
  -v "${CRAWLER_PATH}:/crawler" \
  --restart unless-stopped \
  python:3.11-slim \
  bash -c "\
    cd /crawler && \
    apt-get update > /dev/null 2>&1 && \
    apt-get install -y gcc python3-dev > /dev/null 2>&1 && \
    pip install --no-cache-dir --quiet fastapi 'uvicorn[standard]' requests beautifulsoup4 feedparser newspaper3k lxml lxml_html_clean && \
    sleep 3 && \
    uvicorn main:app --host 0.0.0.0 --port ${INTERNAL_PORT}"

echo -e "${YELLOW}→ Waiting for crawler to start...${NC}"
sleep 12

if docker ps | grep -q "${CRAWLER_CONTAINER}"; then
    echo -e "${GREEN}✓ Crawler is running on n8n-network${NC}"
    echo ""
    echo "  Container: ${CRAWLER_CONTAINER}"
    echo "  Network:   ${DOCKER_NETWORK}"
    echo "  Host URL:  http://localhost:${CRAWLER_PORT}/docs"
    echo "  n8n URL:   http://${CRAWLER_CONTAINER}:${INTERNAL_PORT}"
    echo ""
else
    echo -e "${RED}✗ Failed to start crawler container${NC}"
    docker logs "${CRAWLER_CONTAINER}" --tail 30 || true
    exit 1
fi

echo ""
echo "Done (Windows-friendly crawler setup)."
echo ""

