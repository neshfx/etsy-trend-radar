#!/bin/bash

# Etsy Trend Radar Deployment Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
IMAGE_NAME="etsy-trends-radar"
CONTAINER_NAME="etsy-trends-api"
COMPOSE_FILE="docker-compose.yml"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_dependencies() {
    log_info "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    log_info "Dependencies check passed"
}

create_env_file() {
    if [ ! -f .env ]; then
        log_warn ".env file not found, creating from .env.example"
        cp .env.example .env
        log_warn "Please edit .env file with your configuration before running again"
        exit 1
    fi
    log_info "Environment file exists"
}

create_directories() {
    log_info "Creating necessary directories..."
    mkdir -p data logs docker/ssl
    log_info "Directories created"
}

build_image() {
    log_info "Building Docker image..."
    docker build -t $IMAGE_NAME:latest --target production .
    log_info "Docker image built successfully"
}

deploy_services() {
    log_info "Deploying services with Docker Compose..."
    
    # Stop existing services
    docker-compose -f $COMPOSE_FILE down || true
    
    # Start services
    docker-compose -f $COMPOSE_FILE up -d
    
    log_info "Services deployed successfully"
}

check_health() {
    log_info "Waiting for service to be healthy..."
    
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            log_info "Service is healthy!"
            return 0
        fi
        
        log_info "Attempt $attempt/$max_attempts - waiting for service..."
        sleep 10
        attempt=$((attempt + 1))
    done
    
    log_error "Service failed to become healthy within timeout"
    return 1
}

show_status() {
    log_info "Service status:"
    docker-compose -f $COMPOSE_FILE ps
    
    log_info "Recent logs:"
    docker-compose -f $COMPOSE_FILE logs --tail=20 etsy-trends-api
}

cleanup() {
    log_info "Cleaning up old Docker images..."
    docker image prune -f
    log_info "Cleanup completed"
}

# Main deployment function
deploy() {
    log_info "Starting Etsy Trend Radar deployment..."
    
    check_dependencies
    create_env_file
    create_directories
    build_image
    deploy_services
    
    if check_health; then
        show_status
        cleanup
        log_info "Deployment completed successfully!"
        log_info "API is available at: http://localhost:8000"
        log_info "API documentation: http://localhost:8000/docs"
    else
        log_error "Deployment failed - service is not healthy"
        show_status
        exit 1
    fi
}

# Parse command line arguments
case "${1:-deploy}" in
    "deploy")
        deploy
        ;;
    "stop")
        log_info "Stopping services..."
        docker-compose -f $COMPOSE_FILE down
        log_info "Services stopped"
        ;;
    "restart")
        log_info "Restarting services..."
        docker-compose -f $COMPOSE_FILE restart
        log_info "Services restarted"
        ;;
    "logs")
        docker-compose -f $COMPOSE_FILE logs -f etsy-trends-api
        ;;
    "status")
        show_status
        ;;
    "clean")
        log_info "Cleaning up all containers and images..."
        docker-compose -f $COMPOSE_FILE down -v
        docker rmi $IMAGE_NAME:latest || true
        docker system prune -f
        log_info "Cleanup completed"
        ;;
    "help")
        echo "Usage: $0 [command]"
        echo "Commands:"
        echo "  deploy   - Deploy the application (default)"
        echo "  stop     - Stop all services"
        echo "  restart  - Restart all services"
        echo "  logs     - Show logs"
        echo "  status   - Show service status"
        echo "  clean    - Clean up containers and images"
        echo "  help     - Show this help message"
        ;;
    *)
        log_error "Unknown command: $1"
        echo "Use '$0 help' for available commands"
        exit 1
        ;;
esac