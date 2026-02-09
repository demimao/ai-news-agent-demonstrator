#!/bin/bash

# Dashboard Setup Script
# Clones from git and sets up the dashboard container

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
BASE_DIR="$HOME/SWP-News-Summary"
FRONTEND_PATH="${BASE_DIR}/frontend"
GIT_REPO="https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git"
GIT_BRANCH="frontend/dashboard-ui"
DASHBOARD_PORT="8501"
CONTAINER_NAME="dashboard"
OLD_CONTAINER_NAME="streamlit-frontend"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║              DASHBOARD SETUP (FROM GIT)                    ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo "  Please start Docker Desktop and try again"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"
echo ""

# Check for old container using port 8501
echo "→ Checking for existing containers on port ${DASHBOARD_PORT}..."
OLD_CONTAINERS=$(docker ps -a --filter "publish=${DASHBOARD_PORT}" --format "{{.Names}}")

if [ ! -z "$OLD_CONTAINERS" ]; then
    echo -e "${YELLOW}⚠ Found containers using port ${DASHBOARD_PORT}:${NC}"
    echo "$OLD_CONTAINERS"
    echo ""
    read -p "Stop and remove these containers? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "→ Stopping and removing old containers..."
        for container in $OLD_CONTAINERS; do
            echo "  Stopping $container..."
            docker stop "$container" 2>/dev/null || true
            echo "  Removing $container..."
            docker rm "$container" 2>/dev/null || true
        done
        echo -e "${GREEN}✓ Old containers removed${NC}"
    else
        echo -e "${RED}✗ Cannot continue with port ${DASHBOARD_PORT} already in use${NC}"
        exit 1
    fi
fi

echo ""

# Check if directory already exists
if [ -d "$FRONTEND_PATH" ]; then
    echo -e "${YELLOW}⚠ Directory already exists: $FRONTEND_PATH${NC}"
    echo ""
    
    # Check if it's a git repository
    if [ -d "$FRONTEND_PATH/.git" ]; then
        cd "$FRONTEND_PATH"
        
        # Check for uncommitted changes or untracked files
        if ! git diff-index --quiet HEAD -- 2>/dev/null || [ -n "$(git ls-files --others --exclude-standard)" ]; then
            echo -e "${YELLOW}⚠ Git repository has local changes or untracked files${NC}"
            echo ""
            echo "Options:"
            echo "  1) Discard all changes and pull fresh (RECOMMENDED)"
            echo "  2) Keep current files and skip git update"
            echo "  3) Exit and handle manually"
            echo ""
            read -p "Choose option (1/2/3): " -n 1 -r
            echo
            
            case $REPLY in
                1)
                    echo "→ Discarding all local changes..."
                    git reset --hard
                    git clean -fd
                    
                    CURRENT_BRANCH=$(git branch --show-current)
                    if [ "$CURRENT_BRANCH" != "$GIT_BRANCH" ]; then
                        echo "→ Switching to $GIT_BRANCH branch..."
                        git fetch origin
                        git checkout "$GIT_BRANCH"
                        git reset --hard origin/"$GIT_BRANCH"
                    else
                        echo "→ Pulling latest changes..."
                        git fetch origin
                        git reset --hard origin/"$GIT_BRANCH"
                    fi
                    echo -e "${GREEN}✓ Repository updated${NC}"
                    ;;
                2)
                    echo "→ Using existing files without git update..."
                    ;;
                3)
                    echo "Exiting. You can manually handle git changes with:"
                    echo "  cd $FRONTEND_PATH"
                    echo "  git stash  # or git reset --hard"
                    echo "  git checkout $GIT_BRANCH"
                    echo "  git pull"
                    exit 0
                    ;;
                *)
                    echo -e "${RED}Invalid option. Exiting.${NC}"
                    exit 1
                    ;;
            esac
        else
            # No local changes, safe to update
            read -p "Pull latest changes? (y/N) " -n 1 -r
            echo
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                CURRENT_BRANCH=$(git branch --show-current)
                if [ "$CURRENT_BRANCH" != "$GIT_BRANCH" ]; then
                    echo "→ Switching to $GIT_BRANCH branch..."
                    git fetch origin
                    git checkout "$GIT_BRANCH"
                    git pull origin "$GIT_BRANCH"
                else
                    echo "→ Pulling latest changes..."
                    git pull origin "$GIT_BRANCH"
                fi
            else
                echo "→ Using existing directory without updates..."
            fi
        fi
    else
        # Not a git repo, just use existing files
        echo "→ Using existing directory (not a git repository)..."
        cd "$FRONTEND_PATH"
    fi
else
    # Clone repository
    echo "→ Cloning repository..."
    echo "  Repository: $GIT_REPO"
    echo "  Branch:     $GIT_BRANCH"
    echo ""
    
    mkdir -p "$BASE_DIR"
    cd "$BASE_DIR"
    
    # Clone with credentials
    echo "You'll need to enter your GitLab credentials:"
    git clone -b "$GIT_BRANCH" "$GIT_REPO" temp-clone
    
    if [ ! -d "temp-clone/frontend" ]; then
        echo -e "${RED}✗ Frontend directory not found in repository${NC}"
        rm -rf temp-clone
        exit 1
    fi
    
    # Move frontend directory
    mv temp-clone/frontend frontend
    rm -rf temp-clone
    
    if [ ! -d "$FRONTEND_PATH" ]; then
        echo -e "${RED}✗ Failed to set up frontend directory${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✓ Repository cloned${NC}"
    cd "$FRONTEND_PATH"
fi

echo ""

# Show current directory structure
echo "→ Frontend directory contents:"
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
echo "→ Checking dashboard files..."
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

echo "  Using: $DASHBOARD_FILE"
echo ""

cd "$FRONTEND_PATH"

# Create docker-compose.yml for dashboard only
echo "→ Creating docker-compose.yml..."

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
echo "→ Docker compose configuration:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cat docker-compose.yml
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if required networks exist
echo "→ Checking for required Docker networks..."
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
    read -p "Create missing networks? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        for network in "${MISSING_NETWORKS[@]}"; do
            echo "→ Creating network: $network"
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
echo "→ Cleaning up any existing dashboard deployment..."
docker compose down --remove-orphans 2>/dev/null || true

echo ""
echo "→ Building and starting dashboard..."
echo "  This may take 1-3 minutes on first run..."
echo ""

docker compose up -d --build

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Docker compose failed${NC}"
    echo ""
    echo "→ Checking logs..."
    docker compose logs --tail 50
    exit 1
fi

echo -e "${GREEN}✓ Dashboard container started${NC}"
echo ""

# Wait for service
echo "→ Waiting for dashboard to initialize..."
sleep 5

# Check container
echo ""
echo "→ Container status:"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "NAME|${CONTAINER_NAME}"
echo ""

# Check Dashboard
echo "→ Verifying Dashboard..."
for i in {1..15}; do
    if curl -s http://localhost:${DASHBOARD_PORT} > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Dashboard is ready${NC}"
        break
    fi
    if [ $i -eq 15 ]; then
        echo -e "${YELLOW}⚠ Dashboard may still be initializing${NC}"
        echo "  Check logs: docker compose logs dashboard"
    fi
    sleep 2
done

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    SETUP COMPLETE                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Dashboard:      http://localhost:${DASHBOARD_PORT}"
echo ""
echo "Project path:   ${FRONTEND_PATH}"
echo "Dashboard file: dashboard/${DASHBOARD_FILE}"
echo ""
echo -e "${GREEN}✓ Old streamlit-frontend container replaced${NC}"
echo ""
echo -e "${CYAN}External dependencies (must be running separately):${NC}"
echo "  OpenSearch:   opensearch_internal_net network"
echo "  n8n:          n8n-network"
echo ""
echo "Useful commands:"
echo "  - View logs:       docker compose logs -f dashboard"
echo "  - Stop:            docker compose down"
echo "  - Restart:         docker compose restart dashboard"
echo "  - Rebuild:         docker compose up -d --build dashboard"
echo "  - Update code:     cd $FRONTEND_PATH && git pull && docker compose restart dashboard"
echo ""
