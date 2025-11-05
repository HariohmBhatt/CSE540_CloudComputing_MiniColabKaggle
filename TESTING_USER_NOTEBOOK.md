# User-Notebook and Allocations Testing Guide

This document describes the comprehensive testing suite for the user-notebook functionality and resource allocations in the Mini-Colab system.

## Overview

The testing suite covers:
- Welcome notebook creation and validation
- Docker image configuration and build
- Resource allocation enforcement (CPU, memory, storage)
- MinIO integration and dataset access
- Persistent storage functionality
- API endpoints for allocation management

## Test Files

### 1. Main Test Suite
**File**: `scripts/test-user-notebook-allocations.py`

Comprehensive unit test suite that validates:
- Welcome notebook JSON structure and content
- Dockerfile configuration and components
- Resource allocation form parsing and enforcement
- Environment variable configuration
- MinIO setup and client configuration
- API endpoint structure and consumption calculations
- Persistent volume configuration

**Usage**:
```bash
python3 scripts/test-user-notebook-allocations.py
```

**Integration tests** (requires running services):
```bash
python3 scripts/test-user-notebook-allocations.py --integration
```

### 2. Test Runner Script
**File**: `scripts/run-notebook-tests.sh`

Orchestrates all tests with different configurations and environments.

**Usage**:
```bash
# Run all unit tests
./scripts/run-notebook-tests.sh

# Run with integration tests (requires running Docker services)
./scripts/run-notebook-tests.sh --integration

# Run with Docker-specific tests
./scripts/run-notebook-tests.sh --docker

# Run specific test types
./scripts/run-notebook-tests.sh --no-unit --integration --docker

# Verbose output
./scripts/run-notebook-tests.sh --verbose

# Specify test user for allocation tests
./scripts/run-notebook-tests.sh --user testuser
```

### 3. Welcome Notebook Test
**File**: `scripts/test-welcome-notebook.py`

Focused test for the welcome notebook creation functionality.

**Usage**:
```bash
python3 scripts/test-welcome-notebook.py
```

## Test Categories

### Unit Tests
Run without external dependencies. Test code logic, configuration parsing, and validation.

**Included tests**:
- Welcome notebook creation and JSON structure
- Dockerfile component validation
- Resource allocation form parsing
- Environment variable configuration
- API endpoint structure
- Consumption calculation logic

### Integration Tests
Require running Docker services (MinIO, PostgreSQL, JupyterHub).

**Included tests**:
- Actual MinIO connectivity and bucket access
- Docker container inspection and resource verification
- API endpoint functionality with real services

### Docker Tests
Test Docker image building and container behavior.

**Included tests**:
- Docker image build validation
- Container resource limit enforcement
- Environment variable propagation

## Test Execution Environments

### Development Environment
Run unit tests locally without Docker services:

```bash
./scripts/run-notebook-tests.sh
```

### Full Integration Environment
Run all tests with complete Mini-Colab stack:

```bash
# Start services
docker-compose up -d

# Wait for services to be ready
sleep 30

# Run full test suite
./scripts/run-notebook-tests.sh --integration --docker
```

### CI/CD Environment
For automated testing in CI/CD pipelines:

```bash
# Install dependencies
pip install -r requirements.txt

# Run unit tests
python3 scripts/test-user-notebook-allocations.py

# Build and test Docker image
docker build -t minicolab/user-notebook:test images/user-notebook
docker run --rm minicolab/user-notebook:test python3 -c "import sys; print('Container test passed')"
```

## Test Coverage

### Welcome Notebook (`create_welcome.py`)
- ✅ JSON structure validation
- ✅ Content correctness (resource information, MinIO access)
- ✅ File generation and writing
- ✅ Markdown formatting

### Docker Image (`images/user-notebook/Dockerfile`)
- ✅ Base image configuration
- ✅ MinIO client installation
- ✅ Python package installation
- ✅ Directory structure creation
- ✅ MinIO setup script inclusion

### Resource Allocation (`hub/jupyterhub_config.py`)
- ✅ Form parsing logic
- ✅ CPU limit enforcement (quota/period)
- ✅ Memory limit enforcement
- ✅ Environment variable setting
- ✅ Volume configuration
- ✅ Security settings

### MinIO Integration
- ✅ Client configuration
- ✅ Bucket creation
- ✅ Environment variable setup
- ✅ Dataset access patterns

### API Endpoints (`frontend/api/main.py`)
- ✅ Consumption calculation
- ✅ User notebook listing
- ✅ Resource aggregation
- ✅ Authentication handling

### Persistent Storage
- ✅ Docker volume configuration
- ✅ User-specific volume naming
- ✅ Home directory mounting

## Test Results Interpretation

### Success Indicators
- ✅ **Unit tests pass**: Core functionality is correct
- ✅ **Integration tests pass**: Services work together properly
- ✅ **Docker tests pass**: Containerization is correct
- ✅ **Resource limits enforced**: CPU/memory/storage quotas work
- ✅ **MinIO accessible**: Data access functionality works
- ✅ **API responsive**: Management interfaces function

### Common Failure Points
- **Missing environment variables**: Check MinIO and JupyterHub configuration
- **Docker service not ready**: Wait for services to start (30+ seconds)
- **Network connectivity**: Ensure containers can communicate
- **Resource constraints**: Host system may limit Docker container resources
- **File permissions**: Ensure test user has proper access

## Troubleshooting

### Test Failures
1. **Check service status**:
   ```bash
   docker-compose ps
   docker-compose logs <service_name>
   ```

2. **Verify environment variables**:
   ```bash
   docker-compose exec <service> env | grep -E "(MINIO|JUPYTERHUB|POSTGRES)"
   ```

3. **Check resource availability**:
   ```bash
   docker system info
   docker stats
   ```

4. **Validate configurations**:
   ```bash
   python3 -c "import json; print('JSON validation')"
   docker build --no-cache images/user-notebook
   ```

### Debug Mode
Run tests with verbose output:
```bash
./scripts/run-notebook-tests.sh --verbose
```

Or run individual test components:
```bash
python3 -m unittest scripts.test_user_notebook_allocations.TestUserNotebookAllocations.test_welcome_notebook_creation -v
```

## Continuous Integration

For CI/CD pipelines, use this test matrix:

```yaml
# Example GitHub Actions workflow
test-matrix:
  - test-type: unit
    command: python3 scripts/test-user-notebook-allocations.py
  - test-type: docker
    command: docker build -t test images/user-notebook
  - test-type: integration
    command: ./scripts/run-notebook-tests.sh --integration
    requires: docker-services
```

## Extending Tests

### Adding New Tests
1. Add test methods to `TestUserNotebookAllocations` class
2. Update test runner if needed
3. Document new test coverage

### Test Data
Use fixtures for consistent test data:
- Mock user configurations
- Sample notebook content
- Expected API responses

### Performance Testing
Consider adding:
- Resource allocation timing tests
- Concurrent user spawn tests
- Memory usage validation under load

## Related Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
- [DOCKER_MANAGEMENT.md](DOCKER_MANAGEMENT.md) - Docker operations
- [TESTING_GUIDE.md](TESTING_GUIDE.md) - General testing guide
- [QUICKSTART.md](QUICKSTART.md) - Getting started

## Support

For test failures or questions:
1. Check this guide first
2. Review related documentation
3. Check service logs
4. Open an issue with test output
