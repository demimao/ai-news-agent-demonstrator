#!/bin/bash

# Streamlit Frontend Setup Script
# Clones from git and builds the container from scratch

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
BASE_DIR="$HOME/SWP-News-Summary"
STREAMLIT_PATH="${BASE_DIR}/streamlit-frontend"
GIT_REPO="https://gitlab.fokus.fraunhofer.de/dana/cswspws25.git"
GIT_BRANCH="streamlit-frontend"
CONTAINER_NAME="streamlit-frontend"
STREAMLIT_PORT="8501"
DOCKER_NETWORK="n8n-network"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║          STREAMLIT FRONTEND SETUP (FROM GIT)              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if directory already exists
if [ -d "$STREAMLIT_PATH" ]; then
    echo -e "${YELLOW}⚠ Directory already exists: $STREAMLIT_PATH${NC}"
    echo ""
    read -p "Remove and re-clone? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo " Removing old directory..."
        rm -rf "$STREAMLIT_PATH"
    else
        echo " Using existing directory..."
        cd "$STREAMLIT_PATH"
        
        # Check current branch
        CURRENT_BRANCH=$(git branch --show-current)
        if [ "$CURRENT_BRANCH" != "$GIT_BRANCH" ]; then
            echo " Switching to $GIT_BRANCH branch..."
            git fetch origin
            git checkout "$GIT_BRANCH"
            git pull origin "$GIT_BRANCH"
        else
            echo " Already on $GIT_BRANCH branch"
            git pull origin "$GIT_BRANCH"
        fi
    fi
fi

# Clone repository if needed
if [ ! -d "$STREAMLIT_PATH" ]; then
    echo " Cloning repository..."
    echo "  Repository: $GIT_REPO"
    echo "  Branch:     $GIT_BRANCH"
    echo ""
    
    cd "$BASE_DIR"
    
    # Clone with credentials
    echo "You'll need to enter your GitLab credentials:"
    git clone -b "$GIT_BRANCH" "$GIT_REPO" streamlit-frontend
    
    if [ ! -d "$STREAMLIT_PATH" ]; then
        echo -e "${RED}✗ Failed to clone repository${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✓ Repository cloned${NC}"
fi

cd "$STREAMLIT_PATH"
echo ""

# Show current files
echo " Current directory structure:"
ls -la
echo ""

# Check for Dockerfile
if [ ! -f "Dockerfile" ]; then
    echo -e "${RED}✗ Dockerfile not found${NC}"
    echo "  Expected location: $STREAMLIT_PATH/Dockerfile"
    exit 1
fi

echo -e "${GREEN}✓ Dockerfile found${NC}"
echo ""

# Show Dockerfile
echo " Current Dockerfile:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cat Dockerfile
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Ask about modifying the .py file
echo -e "${CYAN}Which .py file should the container run?${NC}"
echo ""
echo "Current .py files in directory:"
find . -name "*.py" -type f | head -20
echo ""

read -p "Enter the main .py file to run (e.g., app.py, main.py, dashboard.py): " MAIN_PY_FILE

if [ ! -f "$MAIN_PY_FILE" ]; then
    echo -e "${RED}✗ File not found: $MAIN_PY_FILE${NC}"
    echo ""
    read -p "Do you want to create it? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "# Streamlit Frontend Application" > "$MAIN_PY_FILE"
        echo "import streamlit as st" >> "$MAIN_PY_FILE"
        echo "" >> "$MAIN_PY_FILE"
        echo "st.title('News Summary Dashboard')" >> "$MAIN_PY_FILE"
        echo "st.write('Welcome to the News Summary Dashboard')" >> "$MAIN_PY_FILE"
        echo -e "${GREEN}✓ Created basic $MAIN_PY_FILE${NC}"
    else
        exit 1
    fi
fi

echo ""
echo " Will use: $MAIN_PY_FILE"
echo ""

# Ask if they want to modify the Dockerfile
read -p "Do you need to update the Dockerfile to run $MAIN_PY_FILE? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Current CMD/ENTRYPOINT in Dockerfile:"
    grep -E "^(CMD|ENTRYPOINT)" Dockerfile || echo "  (not found)"
    echo ""
    echo "Example CMD line for Streamlit:"
    echo "  CMD [\"streamlit\", \"run\", \"$MAIN_PY_FILE\", \"--server.port=8501\", \"--server.address=0.0.0.0\"]"
    echo ""
    read -p "Press Enter to continue and edit Dockerfile manually, or Ctrl+C to exit..."
    nano Dockerfile
fi

echo ""
# Ensure network exists
echo " Ensuring Docker network exists..."
docker network create ${DOCKER_NETWORK} 2>/dev/null || echo "  (network already exists)"
echo ""

# Stop and remove old container
echo " Cleaning up old container..."
docker stop ${CONTAINER_NAME} 2>/dev/null || true
docker rm ${CONTAINER_NAME} 2>/dev/null || true
echo ""

# Build the image
echo " Building Docker image..."
echo "  This may take several minutes..."
echo ""

docker build -t ${CONTAINER_NAME}-image .

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Docker build failed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Image built successfully${NC}"
echo ""

# Run the container
echo " Starting container..."
docker run -d --name ${CONTAINER_NAME} \
    --network ${DOCKER_NETWORK} \
    -p ${STREAMLIT_PORT}:8501 \
    -v "${STREAMLIT_PATH}:/app" \
    --restart unless-stopped \
    ${CONTAINER_NAME}-image

echo " Waiting for container to start..."
sleep 5

# Check if running
if ! docker ps | grep -q "${CONTAINER_NAME}"; then
    echo -e "${RED}✗ Container failed to start${NC}"
    echo ""
    echo "Container logs:"
    docker logs ${CONTAINER_NAME} --tail 50
    exit 1
fi

echo -e "${GREEN}✓ Container running${NC}"
echo ""

# Test the service
echo " Testing Streamlit frontend..."
sleep 3

if curl -s http://localhost:${STREAMLIT_PORT} > /dev/null; then
    echo -e "${GREEN}✓ Streamlit is accessible${NC}"
else
    echo -e "${YELLOW}⚠ Streamlit may still be initializing${NC}"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    SETUP COMPLETE                          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Container:   ${CONTAINER_NAME}"
echo "Port:        ${STREAMLIT_PORT}"
echo "Path:        ${STREAMLIT_PATH}"
echo "Main file:   ${MAIN_PY_FILE}"
echo ""
echo "Access at:   http://localhost:${STREAMLIT_PORT}"
echo ""
echo "Useful commands:"
echo "  - View logs:    docker logs -f ${CONTAINER_NAME}"
echo "  - Restart:      docker restart ${CONTAINER_NAME}"
echo "  - Stop:         docker stop ${CONTAINER_NAME}"
echo "  - Rebuild:      cd $STREAMLIT_PATH && docker build -t ${CONTAINER_NAME}-image . && docker restart ${CONTAINER_NAME}"
echo ""
