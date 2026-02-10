#!/bin/bash

# n8n Account Setup & Workflow Import Script
# Run this AFTER complete_setup.sh

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR="$HOME/SWP-News-Summary"
N8N_DIR="$BASE_DIR/n8n"
WORKFLOWS_DIR="$N8N_DIR/workflows/n8n-json"
N8N_URL="http://localhost:5678"
N8N_CONTAINER="n8n"

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

print_header() {
    clear
    echo ""
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║                                                              ║"
    echo "║              N8N ACCOUNT & WORKFLOW SETUP                    ║"
    echo "║                                                              ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo ""
}

print_section() {
    echo ""
    echo -e "${BOLD}${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}${CYAN}  $1${NC}"
    echo -e "${BOLD}${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
}

print_step() {
    echo -e "${BLUE}▶${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${CYAN}ℹ${NC} $1"
}

# =============================================================================
# CHECK PREREQUISITES
# =============================================================================

check_prerequisites() {
    print_section "CHECKING PREREQUISITES"
    
    local all_good=true
    
    # Check if n8n container is running
    print_step "Checking n8n container..."
    if ! docker ps | grep -q "$N8N_CONTAINER"; then
        print_error "n8n container is not running"
        echo "       Please run complete_setup.sh first"
        all_good=false
    else
        print_success "n8n container is running"
    fi
    
    # Check if n8n is accessible
    print_step "Checking n8n accessibility..."
    if ! curl -s "$N8N_URL" > /dev/null 2>&1; then
        print_error "n8n is not accessible at $N8N_URL"
        all_good=false
    else
        print_success "n8n is accessible"
    fi
    
    # Check if workflows directory exists
    print_step "Checking workflows directory..."
    if [ ! -d "$WORKFLOWS_DIR" ]; then
        print_warning "Workflows directory not found: $WORKFLOWS_DIR"
        echo "       Will skip workflow import"
        WORKFLOWS_EXIST=false
    else
        workflow_count=$(find "$WORKFLOWS_DIR" -name "*.json" -type f 2>/dev/null | wc -l | tr -d ' ')
        if [ "$workflow_count" -gt 0 ]; then
            print_success "Found $workflow_count workflow(s) to import"
            WORKFLOWS_EXIST=true
        else
            print_warning "No workflow JSON files found"
            WORKFLOWS_EXIST=false
        fi
    fi
    
    echo ""
    
    if [ "$all_good" = false ]; then
        print_error "Prerequisites check failed"
        exit 1
    fi
    
    print_success "All prerequisites satisfied!"
    echo ""
}

# =============================================================================
# GUIDE USER TO CREATE ACCOUNT
# =============================================================================

guide_account_creation() {
    print_section "STEP 1: CREATE N8N ACCOUNT"
    
    echo -e "${CYAN}You need to create an owner account for n8n.${NC}"
    echo ""
    echo -e "${BOLD}Instructions:${NC}"
    echo "  1. n8n will open in your browser automatically"
    echo "  2. Fill in the account creation form:"
    echo "     - Email"
    echo "     - First Name"
    echo "     - Last Name"
    echo "     - Password"
    echo "  3. Click 'Create Account'"
    echo ""
    
    read -p "Press ENTER to open n8n in your browser..."
    
    # Try to open in browser
    if command -v open &> /dev/null; then
        open "$N8N_URL"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "$N8N_URL"
    elif command -v start &> /dev/null; then
        start "$N8N_URL"
    else
        echo ""
        print_info "Please open this URL in your browser:"
        echo "  $N8N_URL"
    fi
    
    echo ""
    print_warning "Complete the account creation in your browser, then return here."
    echo ""
    read -p "Have you created your account? [y/N]: " -n 1 -r
    echo
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_warning "Please complete account creation first, then run this script again."
        exit 0
    fi
    
    echo ""
    print_success "Account created!"
    echo ""
}

# =============================================================================
# PREPARE WORKFLOWS FOR IMPORT
# =============================================================================

prepare_workflows() {
    print_section "STEP 2: PREPARE WORKFLOWS"
    
    if [ "$WORKFLOWS_EXIST" = false ]; then
        print_warning "No workflows found, skipping this step"
        return 0
    fi
    
    print_step "Creating workflows import directory..."
    
    local import_dir="$HOME/n8n-workflows-import"
    mkdir -p "$import_dir"
    
    # Copy workflows to easily accessible location
    print_step "Copying workflow files..."
    cp "$WORKFLOWS_DIR"/*.json "$import_dir/" 2>/dev/null || true
    
    local copied_count=$(ls -1 "$import_dir"/*.json 2>/dev/null | wc -l | tr -d ' ')
    
    print_success "Copied $copied_count workflow(s) to: $import_dir"
    echo ""
    
    print_info "Workflows ready for import:"
    ls -1 "$import_dir"/*.json 2>/dev/null | while read -r file; do
        echo "  • $(basename "$file")"
    done
    
    echo ""
    IMPORT_DIR="$import_dir"
}

# =============================================================================
# GUIDE WORKFLOW IMPORT
# =============================================================================

guide_workflow_import() {
    print_section "STEP 3: IMPORT WORKFLOWS"
    
    if [ "$WORKFLOWS_EXIST" = false ]; then
        print_info "No workflows to import"
        return 0
    fi
    
    echo -e "${CYAN}Now let's import your workflows into n8n.${NC}"
    echo ""
    echo -e "${BOLD}Method 1: Import via n8n Web UI (Recommended)${NC}"
    echo "  1. In n8n, click 'Workflows' in the left sidebar"
    echo "  2. Click the '+' button to add a new workflow"
    echo "  3. Click the '⋮' menu (three dots)"
    echo "  4. Select 'Import from File'"
    echo "  5. Navigate to: $IMPORT_DIR"
    echo "  6. Select a workflow JSON file"
    echo "  7. Repeat for each workflow"
    echo ""
    
    echo -e "${BOLD}Method 2: Import via Docker CLI${NC}"
    echo "  Run this command for each workflow:"
    echo ""
    
    if [ -d "$IMPORT_DIR" ]; then
        for workflow in "$IMPORT_DIR"/*.json; do
            if [ -f "$workflow" ]; then
                workflow_name=$(basename "$workflow")
                echo "  docker exec -i $N8N_CONTAINER n8n import:workflow --input=/dev/stdin < \"$workflow\""
            fi
        done
    fi
    
    echo ""
    echo -e "${BOLD}Method 3: Quick Import All${NC}"
    echo "  Copy all workflows into the n8n container and import:"
    echo ""
    echo "  docker cp \"$IMPORT_DIR\" $N8N_CONTAINER:/workflows"
    echo "  docker exec $N8N_CONTAINER sh -c 'for f in /workflows/*.json; do n8n import:workflow --input=\"\\\$f\"; done'"
    echo ""
    
    read -p "Would you like to use Method 3 (Quick Import All)? [Y/n]: " -n 1 -r
    echo
    echo ""
    
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        print_step "Importing workflows..."
        
        # Copy workflows into container
        if docker cp "$IMPORT_DIR" "$N8N_CONTAINER:/tmp/workflows" 2>/dev/null; then
            print_success "Workflows copied to container"
            
            # Import each workflow
            docker exec "$N8N_CONTAINER" sh -c '
                success=0
                failed=0
                for f in /tmp/workflows/*.json; do
                    if [ -f "$f" ]; then
                        echo "Importing $(basename "$f")..."
                        if n8n import:workflow --input="$f" 2>/dev/null; then
                            success=$((success + 1))
                        else
                            failed=$((failed + 1))
                        fi
                    fi
                done
                echo ""
                echo "Import complete: $success succeeded, $failed failed"
            '
            
            echo ""
            print_success "Workflow import completed!"
        else
            print_error "Failed to copy workflows to container"
            print_info "Please use Method 1 (Web UI) to import manually"
        fi
    else
        print_info "You can import workflows manually using Method 1 or 2"
    fi
    
    echo ""
}

# =============================================================================
# FINAL INSTRUCTIONS
# =============================================================================

print_final_instructions() {
    print_section "✓ SETUP COMPLETE!"
    
    echo -e "${GREEN}Your n8n instance is ready!${NC}"
    echo ""
    
    echo -e "${BOLD}Access n8n:${NC}"
    echo "  URL: $N8N_URL"
    echo ""
    
    if [ "$WORKFLOWS_EXIST" = true ]; then
        echo -e "${BOLD}Workflows Location:${NC}"
        echo "  Original: $WORKFLOWS_DIR"
        echo "  Import: $IMPORT_DIR"
        echo ""
    fi
    
    echo -e "${BOLD}Next Steps:${NC}"
    echo "  1. Open n8n at: $N8N_URL"
    echo "  2. Review imported workflows (if any)"
    echo "  3. Configure workflow credentials if needed:"
    echo "     • OpenSearch: https://opensearch:9200 (admin/admin)"
    echo "     • LLM Service: http://llm-service:8001"
    echo "     • Crawler: http://crawler-api:8003"
    echo "     • Ollama: http://ollama:11434"
    echo "  4. Activate workflows as needed"
    echo ""
    
    echo -e "${BOLD}Useful Commands:${NC}"
    echo "  • View n8n logs:     docker logs -f n8n"
    echo "  • Restart n8n:       docker restart n8n"
    echo "  • Stop n8n:          docker stop n8n"
    echo ""
    
    print_success "n8n setup complete!"
    echo ""
}

# =============================================================================
# MAIN EXECUTION
# =============================================================================

main() {
    print_header
    check_prerequisites
    guide_account_creation
    prepare_workflows
    guide_workflow_import
    print_final_instructions
}

# Run main function
main "$@"