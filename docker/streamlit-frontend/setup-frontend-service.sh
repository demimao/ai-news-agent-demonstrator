#!/bin/bash

# Dashboard Setup Script - Fixed for cloned branch structure

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║              DASHBOARD SETUP (FIXED)                       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Configuration
BASE_DIR="$HOME/SWP-News-Summary"
FRONTEND_DIR="$BASE_DIR/frontend"
DASHBOARD_PORT="8501"
CONTAINER_NAME="dashboard"
OLD_CONTAINER_NAME="streamlit-frontend"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo "  Please start Docker Desktop and try again"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"
echo ""

# Check for old container using port 8501
echo -e "${YELLOW}→ Checking for existing containers on port ${DASHBOARD_PORT}...${NC}"
OLD_CONTAINERS=$(docker ps -a --filter "publish=${DASHBOARD_PORT}" --format "{{.Names}}")

if [ ! -z "$OLD_CONTAINERS" ]; then
    echo -e "${YELLOW}⚠ Found containers using port ${DASHBOARD_PORT}:${NC}"
    echo "$OLD_CONTAINERS"
    echo ""
    echo "Stopping and removing old containers..."
    for container in $OLD_CONTAINERS; do
        docker stop "$container" 2>/dev/null || true
        docker rm "$container" 2>/dev/null || true
    done
    echo -e "${GREEN}✓ Old containers removed${NC}"
fi

echo ""

# Check if frontend directory exists
if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}✗ Frontend directory not found: $FRONTEND_DIR${NC}"
    exit 1
fi

cd "$FRONTEND_DIR" || exit 1
echo -e "${GREEN}✓ Found frontend directory${NC}"
echo -e "${CYAN}ℹ Working directory: $(pwd)${NC}"
echo ""

# Show directory structure
echo -e "${YELLOW}→ Frontend directory contents:${NC}"
ls -la
echo ""

# Check for dashboard directory
if [ ! -d "dashboard" ]; then
    echo -e "${RED}✗ dashboard/ directory not found${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Dashboard directory found${NC}"
echo ""

# Check for main dashboard file
echo -e "${YELLOW}→ Checking dashboard files...${NC}"
cd dashboard
ls -la
echo ""

DASHBOARD_FILE=""
if [ -f "app.py" ]; then
    DASHBOARD_FILE="app.py"
elif [ -f "app1.py" ]; then
    DASHBOARD_FILE="app1.py"
else
    echo -e "${YELLOW}⚠ No app.py or app1.py found${NC}"
    read -p "Enter the main dashboard Python file name: " DASHBOARD_FILE
    if [ ! -f "$DASHBOARD_FILE" ]; then
        echo -e "${RED}✗ File not found: $DASHBOARD_FILE${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}✓ Using dashboard file: $DASHBOARD_FILE${NC}"
echo ""

cd "$FRONTEND_DIR"

# Create docker-compose.yml for dashboard
echo -e "${YELLOW}→ Creating docker-compose.yml...${NC}"

cat > docker-compose.yml << EOF
version: '3.8'

services:
  dashboard:
    build:
      context: ./dashboard
    container_name: ${CONTAINER_NAME}
    ports:
      - "${DASHBOARD_PORT}:8501"
    volumes:
      - ./dashboard/${DASHBOARD_FILE}:/app/${DASHBOARD_FILE}
      - ./dashboard:/app
    environment:
      - OPENSEARCH_USER=admin
      - OPENSEARCH_PASS=admin
    networks:
      - opensearch_internal_net
      - n8n-network
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped

networks:
  opensearch_internal_net:
    external: true
  n8n-network:
    external: true
EOF

echo -e "${GREEN}✓ docker-compose.yml created${NC}"
echo ""

# Show docker-compose.yml
echo -e "${YELLOW}→ Docker compose configuration:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cat docker-compose.yml
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if required networks exist
echo -e "${YELLOW}→ Checking for required Docker networks...${NC}"
MISSING_NETWORKS=()

if ! docker network ls | grep -q "opensearch_internal_net"; then
    MISSING_NETWORKS+=("opensearch_internal_net")
fi

if ! docker network ls | grep -q "n8n-network"; then
    MISSING_NETWORKS+=("n8n-network")
fi

if [ ${#MISSING_NETWORKS[@]} -gt 0 ]; then
    echo -e "${YELLOW}⚠ Missing required networks:${NC}"
    for network in "${MISSING_NETWORKS[@]}"; do
        echo "  - $network"
    done
    echo ""
    read -p "Create missing networks? [Y/n]: " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        for network in "${MISSING_NETWORKS[@]}"; do
            echo -e "${YELLOW}→ Creating network: $network${NC}"
            docker network create "$network"
        done
        echo -e "${GREEN}✓ Networks created${NC}"
    else
        echo -e "${RED}✗ Cannot continue without required networks${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}✓ All required networks exist${NC}"
echo ""

# Clean up any existing dashboard container from docker-compose
echo -e "${YELLOW}→ Cleaning up any existing dashboard deployment...${NC}"
if command -v docker-compose &> /dev/null; then
    docker-compose down --remove-orphans 2>/dev/null || true
else
    docker compose down --remove-orphans 2>/dev/null || true
fi

echo ""
echo -e "${YELLOW}→ Building and starting dashboard...${NC}"
echo "  This may take 1-3 minutes on first run..."
echo ""

if command -v docker-compose &> /dev/null; then
    docker-compose up -d --build
else
    docker compose up -d --build
fi

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Docker compose failed${NC}"
    echo ""
    echo -e "${YELLOW}→ Checking logs...${NC}"
    if command -v docker-compose &> /dev/null; then
        docker-compose logs --tail 50
    else
        docker compose logs --tail 50
    fi
    exit 1
fi

echo -e "${GREEN}✓ Dashboard container started${NC}"
echo ""

# Wait for service
echo -e "${YELLOW}→ Waiting for dashboard to initialize...${NC}"
sleep 5

# Check container
echo ""
echo -e "${YELLOW}→ Container status:${NC}"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "NAME|${CONTAINER_NAME}"
echo ""

# Check Dashboard
echo -e "${YELLOW}→ Verifying Dashboard...${NC}"
for i in {1..15}; do
    if curl -s http://localhost:${DASHBOARD_PORT} > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Dashboard is ready${NC}"
        break
    fi
    if [ $i -eq 15 ]; then
        echo -e "${YELLOW}⚠ Dashboard may still be initializing${NC}"
        echo ""
        echo -e "${YELLOW}→ Recent logs:${NC}"
        if command -v docker-compose &> /dev/null; then
            docker-compose logs --tail 30 dashboard
        else
            docker compose logs --tail 30 dashboard
        fi
    fi
    sleep 2
done

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    SETUP COMPLETE                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}Dashboard:      http://localhost:${DASHBOARD_PORT}${NC}"
echo ""
echo "Project path:   ${FRONTEND_DIR}"
echo "Dashboard file: dashboard/${DASHBOARD_FILE}"
echo ""
echo -e "${CYAN}External dependencies (must be running separately):${NC}"
echo "  OpenSearch:   opensearch_internal_net network"
echo "  n8n:          n8n-network"
echo ""
echo "Useful commands:"
if command -v docker-compose &> /dev/null; then
    echo "  - View logs:       docker-compose logs -f dashboard"
    echo "  - Stop:            docker-compose down"
    echo "  - Restart:         docker-compose restart dashboard"
    echo "  - Rebuild:         docker-compose up -d --build dashboard"
else
    echo "  - View logs:       docker compose logs -f dashboard"
    echo "  - Stop:            docker compose down"
    echo "  - Restart:         docker compose restart dashboard"
    echo "  - Rebuild:         docker compose up -d --build dashboard"
fi
echo ""