#!/bin/bash

# Test runner script for Etsy Trend Radar

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to run tests locally
run_local_tests() {
    log_info "Running tests locally..."
    
    # Check if virtual environment exists
    if [ ! -d "venv" ] && [ ! -d "env" ]; then
        log_warn "No virtual environment found. Creating one..."
        python -m venv venv
        source venv/bin/activate
        pip install -r requirements.txt
    else
        # Activate existing virtual environment
        if [ -d "venv" ]; then
            source venv/bin/activate
        else
            source env/bin/activate
        fi
    fi
    
    # Install Playwright browsers if needed
    if ! playwright install --help &> /dev/null; then
        log_info "Installing Playwright browsers..."
        playwright install chromium
    fi
    
    # Run tests
    log_info "Executing pytest..."
    pytest -v --tb=short --color=yes
    
    log_info "Local tests completed"
}

# Function to run tests in Docker
run_docker_tests() {
    log_info "Running tests in Docker..."
    
    # Build test image
    docker build -t etsy-trends-test --target development .
    
    # Run tests in container
    docker run --rm \
        -e DATABASE_URL=sqlite:///./test_etsy_trends.db \
        -e LOG_LEVEL=ERROR \
        etsy-trends-test \
        pytest -v --tb=short --color=yes
    
    log_info "Docker tests completed"
}

# Function to run tests with coverage
run_coverage_tests() {
    log_info "Running tests with coverage..."
    
    # Install coverage if not present
    pip install coverage pytest-cov
    
    # Run tests with coverage
    pytest --cov=src --cov-report=html --cov-report=term-missing
    
    log_info "Coverage report generated in htmlcov/"
}

# Function to run specific test file or pattern
run_specific_tests() {
    local test_pattern="$1"
    log_info "Running specific tests: $test_pattern"
    
    pytest -v --tb=short --color=yes -k "$test_pattern"
}

# Function to run tests with different markers
run_marker_tests() {
    local marker="$1"
    log_info "Running tests with marker: $marker"
    
    pytest -v --tb=short --color=yes -m "$marker"
}

# Main test execution
case "${1:-local}" in
    "local")
        run_local_tests
        ;;
    "docker")
        run_docker_tests
        ;;
    "coverage")
        run_coverage_tests
        ;;
    "specific")
        if [ -z "$2" ]; then
            log_error "Please provide test pattern for specific tests"
            exit 1
        fi
        run_specific_tests "$2"
        ;;
    "marker")
        if [ -z "$2" ]; then
            log_error "Please provide marker name"
            exit 1
        fi
        run_marker_tests "$2"
        ;;
    "all")
        log_info "Running all test suites..."
        run_local_tests
        run_coverage_tests
        run_docker_tests
        log_info "All test suites completed"
        ;;
    "help")
        echo "Usage: $0 [command] [options]"
        echo "Commands:"
        echo "  local          - Run tests locally (default)"
        echo "  docker         - Run tests in Docker container"
        echo "  coverage       - Run tests with coverage report"
        echo "  specific <pattern> - Run specific tests matching pattern"
        echo "  marker <marker>    - Run tests with specific marker"
        echo "  all            - Run all test suites"
        echo "  help           - Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0 specific test_keyword"
        echo "  $0 marker unit"
        echo "  $0 coverage"
        ;;
    *)
        log_error "Unknown command: $1"
        echo "Use '$0 help' for available commands"
        exit 1
        ;;
esac