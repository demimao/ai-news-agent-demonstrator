#!/bin/bash

#############################################
# Frontend Dashboard Setup Script
# Deploys Streamlit dashboard from frontend/dashboard-ui branch
#############################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Frontend Dashboard Setup${NC}"
echo -e "${GREEN}========================================${NC}"

# Configuration
REPO_DIR="$HOME/SWP-News-Summary"
FRONTEND_DIR="$REPO_DIR/frontend"
BRANCH="frontend/dashboard-ui"
COMPOSE_FILE="$FRONTEND_DIR/docker-compose.yml"
OLD_CONTAINER="streamlit-frontend"

# Step 1: Navigate to repo
echo -e "\n${YELLOW}Step 1: Navigating to repository...${NC}"
cd "$REPO_DIR" || exit 1
echo -e "${GREEN}✓ In directory: $(pwd)${NC}"

# Step 2: Fetch latest changes
echo -e "\n${YELLOW}Step 2: Fetching latest changes...${NC}"
git fetch origin "$BRANCH"
echo -e "${GREEN}✓ Fetched latest from origin/${BRANCH}${NC}"

# Step 3: Check if branch exists locally
echo -e "\n${YELLOW}Step 3: Checking out branch...${NC}"
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
    # Branch exists locally, switch to it
    git checkout "$BRANCH"
    echo -e "${GREEN}✓ Switched to existing branch: $BRANCH${NC}"
else
    # Branch doesn't exist locally, create from remote
    git checkout -b "$BRANCH" "origin/$BRANCH"
    echo -e "${GREEN}✓ Created and switched to branch: $BRANCH${NC}"
fi

# Step 4: Handle conflicts (if any)
echo -e "\n${YELLOW}Step 4: Handling potential conflicts...${NC}"
if git status --porcelain | grep -q "^UU\|^AA\|^DD"; then
    echo -e "${RED}⚠ Merge conflicts detected!${NC}"
    echo -e "Choose an option:"
    echo "  1) Reset to remote (discard local changes)"
    echo "  2) Stash local changes and apply remote"
    echo "  3) Abort and fix manually"
    read -p "Enter choice (1-3): " choice
    
    case $choice in
        1)
            git reset --hard "origin/$BRANCH"
            echo -e "${GREEN}✓ Reset to remote version${NC}"
            ;;
        2)
            git stash
            git reset --hard "origin/$BRANCH"
            echo -e "${GREEN}✓ Stashed local changes and applied remote${NC}"
            ;;
        3)
            echo -e "${RED}Aborting. Please resolve conflicts manually.${NC}"
            exit 1
            ;;
        *)
            echo -e "${RED}Invalid choice. Aborting.${NC}"
            exit 1
            ;;
    esac
else
    # No conflicts, just pull
    git pull origin "$BRANCH" || {
        echo -e "${YELLOW}⚠ Pull failed, trying reset...${NC}"
        git reset --hard "origin/$BRANCH"
    }
    echo -e "${GREEN}✓ Updated to latest version${NC}"
fi

# Step 5: Verify frontend directory structure
echo -e "\n${YELLOW}Step 5: Verifying frontend structure...${NC}"
if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}✗ Frontend directory not found!${NC}"
    exit 1
fi

cd "$FRONTEND_DIR"
echo -e "${GREEN}✓ Frontend directory exists${NC}"

# Check for required files
REQUIRED_FILES=("docker-compose.yml" "dashboard/app.py" "dashboard/config.py" "dashboard/opensearch.py")
for file in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        echo -e "${RED}✗ Missing required file: $file${NC}"
        exit 1
    fi
done
echo -e "${GREEN}✓ All required files present${NC}"

# Step 6: Stop and remove old container
echo -e "\n${YELLOW}Step 6: Removing old frontend container...${NC}"
if docker ps -a --format '{{.Names}}' | grep -q "^${OLD_CONTAINER}$"; then
    echo -e "${YELLOW}Stopping and removing old container: $OLD_CONTAINER${NC}"
    docker stop "$OLD_CONTAINER" 2>/dev/null || true
    docker rm "$OLD_CONTAINER" 2>/dev/null || true
    echo -e "${GREEN}✓ Removed old container${NC}"
else
    echo -e "${GREEN}✓ No old container to remove${NC}"
fi

# Also stop any existing dashboard container from compose
if docker compose ps --format '{{.Name}}' 2>/dev/null | grep -q "dashboard"; then
    echo -e "${YELLOW}Stopping existing dashboard container...${NC}"
    docker compose down
    echo -e "${GREEN}✓ Stopped existing dashboard${NC}"
fi

# Step 7: Verify networks exist
echo -e "\n${YELLOW}Step 7: Verifying Docker networks...${NC}"
REQUIRED_NETWORKS=("opensearch_internal_net" "n8n-network")
for network in "${REQUIRED_NETWORKS[@]}"; do
    if ! docker network inspect "$network" >/dev/null 2>&1; then
        echo -e "${RED}✗ Network $network does not exist!${NC}"
        echo -e "${YELLOW}Creating network: $network${NC}"
        docker network create "$network"
    fi
done
echo -e "${GREEN}✓ All required networks exist${NC}"

# Step 8: Build and start the dashboard
echo -e "\n${YELLOW}Step 8: Building and starting dashboard...${NC}"
docker compose up -d --build

# Wait for container to be healthy
echo -e "${YELLOW}Waiting for dashboard to start...${NC}"
sleep 5

# Step 9: Verify deployment
echo -e "\n${YELLOW}Step 9: Verifying deployment...${NC}"
if docker compose ps | grep -q "dashboard.*Up"; then
    echo -e "${GREEN}✓ Dashboard is running!${NC}"
    
    # Show container info
    echo -e "\n${GREEN}Container Information:${NC}"
    docker compose ps
    
    # Show logs
    echo -e "\n${GREEN}Recent logs:${NC}"
    docker compose logs --tail=20 dashboard
    
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}✓ Setup Complete!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e "Dashboard URL: ${YELLOW}http://localhost:8501${NC}"
    echo -e "\nUseful commands:"
    echo -e "  View logs:    ${YELLOW}docker compose logs -f dashboard${NC}"
    echo -e "  Restart:      ${YELLOW}docker compose restart dashboard${NC}"
    echo -e "  Stop:         ${YELLOW}docker compose down${NC}"
    echo -e "  Rebuild:      ${YELLOW}docker compose up -d --build${NC}"
else
    echo -e "${RED}✗ Dashboard failed to start!${NC}"
    echo -e "\n${RED}Container status:${NC}"
    docker compose ps
    echo -e "\n${RED}Container logs:${NC}"
    docker compose logs dashboard
    exit 1
fi