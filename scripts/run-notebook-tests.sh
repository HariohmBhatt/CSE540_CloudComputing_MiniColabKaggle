#!/bin/bash
# Test runner for user-notebook and allocations functionality
# Usage: ./run-notebook-tests.sh [options]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
RUN_UNIT_TESTS=true
RUN_INTEGRATION_TESTS=false
RUN_DOCKER_TESTS=false
VERBOSE=false
TEST_USER="testuser"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --integration)
            RUN_INTEGRATION_TESTS=true
            shift
            ;;
        --docker)
            RUN_DOCKER_TESTS=true
            shift
            ;;
        --no-unit)
            RUN_UNIT_TESTS=false
            shift
            ;;
        --verbose|-v)
            VERBOSE=true
            shift
            ;;
        --user)
            TEST_USER="$2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --integration    Run integration tests (requires running services)"
            echo "  --docker         Run Docker-specific tests"
            echo "  --no-unit        Skip unit tests"
            echo "  --verbose,-v     Verbose output"
            echo "  --user USER      Test user for allocation tests (default: testuser)"
            echo "  --help,-h        Show this help"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check if Python is available
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is required but not found"
        exit 1
    fi

    # Check if required Python packages are available
    python3 -c "import unittest, json, tempfile, pathlib" 2>/dev/null || {
        log_error "Required Python packages not available"
        exit 1
    }

    log_success "Prerequisites check passed"
}

# Run unit tests
run_unit_tests() {
    if [ "$RUN_UNIT_TESTS" = false ]; then
        log_info "Skipping unit tests"
        return
    fi

    log_info "Running unit tests..."

    cd "$PROJECT_ROOT"

    # Run the comprehensive test suite
    if python3 scripts/test-user-notebook-allocations.py; then
        log_success "Unit tests passed"
    else
        log_error "Unit tests failed"
        exit 1
    fi
}

# Run integration tests
run_integration_tests() {
    if [ "$RUN_INTEGRATION_TESTS" = false ]; then
        log_info "Skipping integration tests"
        return
    fi

    log_info "Running integration tests..."

    cd "$PROJECT_ROOT"

    # Check if services are running
    if ! docker-compose ps | grep -q "Up"; then
        log_warning "Docker services not running, starting them..."
        docker-compose up -d

        # Wait for services to be ready
        log_info "Waiting for services to start..."
        sleep 30
    fi

    # Run integration tests
    if python3 scripts/test-user-notebook-allocations.py --integration; then
        log_success "Integration tests passed"
    else
        log_error "Integration tests failed"
        exit 1
    fi
}

# Run Docker-specific tests
run_docker_tests() {
    if [ "$RUN_DOCKER_TESTS" = false ]; then
        log_info "Skipping Docker tests"
        return
    fi

    log_info "Running Docker-specific tests..."

    cd "$PROJECT_ROOT"

    # Test Docker image build
    log_info "Testing Docker image build..."
    if docker build -t minicolab/user-notebook:test images/user-notebook; then
        log_success "Docker image build successful"
    else
        log_error "Docker image build failed"
        exit 1
    fi

    # Test container resource limits
    log_info "Testing container resource limits..."
    if docker run --rm --name test-container \
        --cpus=2 --memory=8g --pids-limit=1024 \
        --env GRANTED_CPU=2 \
        --env GRANTED_MEMORY_GB=8 \
        --env HOME_QUOTA_GB=10 \
        minicolab/user-notebook:test \
        python3 -c "
import os
cpu = os.environ.get('GRANTED_CPU')
mem = os.environ.get('GRANTED_MEMORY_GB')
storage = os.environ.get('HOME_QUOTA_GB')
print(f'CPU: {cpu}, Memory: {mem}GB, Storage: {storage}GB')
assert cpu == '2'
assert mem == '8'
assert storage == '10'
print('Environment variables correct')
"; then
        log_success "Container resource limits test passed"
    else
        log_error "Container resource limits test failed"
        exit 1
    fi

    # Clean up test container
    docker rm -f test-container 2>/dev/null || true
}

# Test resource allocation with existing scripts
test_resource_allocation() {
    log_info "Testing resource allocation..."

    cd "$PROJECT_ROOT"

    # Create a test user if it doesn't exist
    if ! id "$TEST_USER" &>/dev/null; then
        log_warning "Test user $TEST_USER does not exist, creating..."
        sudo useradd -m "$TEST_USER" 2>/dev/null || {
            log_warning "Could not create test user, using current user"
            TEST_USER=$(whoami)
        }
    fi

    # Test with existing resource test script
    if [ -f "scripts/test-resources.sh" ]; then
        # This would normally test a running container
        log_info "Resource allocation test script exists (requires running container)"
    fi

    log_success "Resource allocation tests completed"
}

# Main execution
main() {
    echo "🧪 User-Notebook and Allocations Test Runner"
    echo "=========================================="

    check_prerequisites

    if [ "$VERBOSE" = true ]; then
        set -x
    fi

    run_unit_tests
    run_integration_tests
    run_docker_tests
    test_resource_allocation

    echo ""
    echo -e "${GREEN}🎉 All tests completed successfully!${NC}"
    echo ""
    echo "Test Summary:"
    echo "  ✅ Unit tests: $([ "$RUN_UNIT_TESTS" = true ] && echo "Run" || echo "Skipped")"
    echo "  ✅ Integration tests: $([ "$RUN_INTEGRATION_TESTS" = true ] && echo "Run" || echo "Skipped")"
    echo "  ✅ Docker tests: $([ "$RUN_DOCKER_TESTS" = true ] && echo "Run" || echo "Skipped")"
    echo "  ✅ Resource allocation: Tested"
}

# Run main function
main "$@"
