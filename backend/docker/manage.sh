#!/bin/bash
# QA Test Execution Service - Setup and Management Script

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

log() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%H:%M:%S')] ERROR: $1${NC}" >&2
}

warn() {
    echo -e "${YELLOW}[$(date +'%H:%M:%S')] WARNING: $1${NC}"
}

success() {
    echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"
}

header() {
    echo -e "${PURPLE}"
    echo "=================================="
    echo "$1"
    echo "=================================="
    echo -e "${NC}"
}

# Check Docker and Docker Compose
check_dependencies() {
    log "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    success "Dependencies check passed"
}

# Setup environment file
setup_env() {
    log "Setting up environment configuration..."
    
    ENV_FILE="$PROJECT_ROOT/.env"
    ENV_TEMPLATE="$PROJECT_ROOT/docker/.env.template"
    
    if [ ! -f "$ENV_FILE" ]; then
        if [ -f "$ENV_TEMPLATE" ]; then
            cp "$ENV_TEMPLATE" "$ENV_FILE"
            success "Created .env file from template"
            warn "Please review and update the .env file with your configuration"
        else
            error "Environment template not found at $ENV_TEMPLATE"
            exit 1
        fi
    else
        log ".env file already exists, skipping creation"
    fi
}

# Build Docker images
build_images() {
    log "Building Docker images..."
    
    cd "$PROJECT_ROOT"
    
    if docker-compose build; then
        success "Docker images built successfully"
    else
        error "Failed to build Docker images"
        exit 1
    fi
}

# Start services
start_services() {
    local profile="${1:-}"
    
    log "Starting services..."
    
    cd "$PROJECT_ROOT"
    
    local compose_cmd="docker-compose up -d"
    if [ -n "$profile" ]; then
        compose_cmd="$compose_cmd --profile $profile"
    fi
    
    if eval $compose_cmd; then
        success "Services started successfully"
        show_status
    else
        error "Failed to start services"
        exit 1
    fi
}

# Stop services
stop_services() {
    log "Stopping services..."
    
    cd "$PROJECT_ROOT"
    
    if docker-compose down; then
        success "Services stopped successfully"
    else
        error "Failed to stop services"
        exit 1
    fi
}

# Show service status
show_status() {
    log "Service status:"
    cd "$PROJECT_ROOT"
    docker-compose ps
    
    echo ""
    log "Service URLs:"
    echo "  API Server: http://localhost:8080"
    echo "  API Docs: http://localhost:8080/docs"
    echo "  MinIO Console: http://localhost:9001"
    echo "  RQ Dashboard: http://localhost:9181"
    echo "  VNC Server: vnc://localhost:5900"
}

# View logs
show_logs() {
    local service="${1:-}"
    
    cd "$PROJECT_ROOT"
    
    if [ -n "$service" ]; then
        log "Showing logs for $service..."
        docker-compose logs -f "$service"
    else
        log "Showing logs for all services..."
        docker-compose logs -f
    fi
}

# Clean up everything
cleanup() {
    log "Cleaning up all containers, images, and volumes..."
    
    cd "$PROJECT_ROOT"
    
    # Stop and remove containers
    docker-compose down --volumes --remove-orphans
    
    # Remove images
    docker-compose down --rmi all 2>/dev/null || true
    
    # Prune Docker system
    docker system prune -f
    
    success "Cleanup completed"
}

# Run database migrations
migrate_db() {
    log "Running database migrations..."
    
    cd "$PROJECT_ROOT"
    
    if docker-compose run --rm migration; then
        success "Database migrations completed"
    else
        error "Database migrations failed"
        exit 1
    fi
}

# Create test data
create_test_data() {
    log "Creating test data..."
    
    cd "$PROJECT_ROOT"
    
    # This would run a script to create sample test specs
    warn "Test data creation not implemented yet"
}

# Show help
show_help() {
    header "QA Test Execution Service - Management Script"
    
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  setup                 Initial setup (dependencies, env, build)"
    echo "  build                 Build Docker images"
    echo "  start [profile]       Start all services (optional: proxy profile)"
    echo "  stop                  Stop all services"
    echo "  restart [profile]     Restart all services"
    echo "  status                Show service status"
    echo "  logs [service]        Show logs (all services or specific service)"
    echo "  migrate               Run database migrations"
    echo "  cleanup               Clean up containers, images, and volumes"
    echo "  test-data             Create test data"
    echo ""
    echo "Examples:"
    echo "  $0 setup              # Initial setup"
    echo "  $0 start              # Start core services"
    echo "  $0 start proxy        # Start with nginx reverse proxy"
    echo "  $0 logs api           # Show API logs"
    echo "  $0 logs               # Show all logs"
    echo ""
    echo "Profiles:"
    echo "  proxy                 Include nginx reverse proxy"
}

# Main execution
main() {
    case "${1:-help}" in
        setup)
            header "Initial Setup"
            check_dependencies
            setup_env
            build_images
            success "Setup completed! Run '$0 start' to start services."
            ;;
        build)
            header "Building Images"
            check_dependencies
            build_images
            ;;
        start)
            header "Starting Services"
            check_dependencies
            start_services "${2:-}"
            ;;
        stop)
            header "Stopping Services"
            stop_services
            ;;
        restart)
            header "Restarting Services"
            stop_services
            start_services "${2:-}"
            ;;
        status)
            header "Service Status"
            show_status
            ;;
        logs)
            header "Service Logs"
            show_logs "${2:-}"
            ;;
        migrate)
            header "Database Migration"
            check_dependencies
            migrate_db
            ;;
        cleanup)
            header "Cleanup"
            cleanup
            ;;
        test-data)
            header "Test Data Creation"
            create_test_data
            ;;
        help|--help|-h|"")
            show_help
            ;;
        *)
            error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"