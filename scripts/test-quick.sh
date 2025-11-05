#!/bin/bash
# Quick Test Script for Mini-Colab
# Runs basic infrastructure and connectivity tests

set -e

echo "====================================="
echo "Mini-Colab Quick Test Suite"
echo "====================================="
echo ""

# Test 1: Services Running
echo "📊 Test 1: Services Status"
if docker compose ps | grep -q "Up"; then
    echo "✅ Services are running"
else
    echo "❌ Services not running. Run 'make start' first"
    exit 1
fi
echo ""

# Test 2: Network Exists
echo "🌐 Test 2: Docker Network"
if docker network ls | grep -q "minicolab-net"; then
    echo "✅ Network 'minicolab-net' exists"
else
    echo "❌ Network not found"
    exit 1
fi
echo ""

# Test 3: MinIO Buckets
echo "🪣 Test 3: MinIO Buckets"
BUCKETS=$(docker exec minio mc alias set local http://localhost:9000 minioadmin minioadmin123 2>/dev/null && \
          docker exec minio mc ls local 2>/dev/null | wc -l)
if [ "$BUCKETS" -ge 4 ]; then
    echo "✅ MinIO buckets created ($BUCKETS found)"
else
    echo "⚠️  Expected 4 buckets, found $BUCKETS"
fi
echo ""

# Test 4: Connectivity
echo "🔗 Test 4: Service Connectivity"
if curl -k -s https://localhost/ > /dev/null; then
    echo "✅ JupyterHub accessible"
else
    echo "❌ JupyterHub not accessible"
fi

if curl -s http://localhost:9001 > /dev/null; then
    echo "✅ MinIO console accessible"
else
    echo "❌ MinIO console not accessible"
fi
echo ""

# Test 5: Images Available
echo "🐳 Test 5: Docker Images"
if docker images | grep -q "minicolab/datascience"; then
    echo "✅ Notebook image built"
else
    echo "⚠️  Notebook image not found. Run 'make build-nb'"
fi

if docker images | grep -q "project_cloud-hub\|jupyterhub"; then
    echo "✅ Hub image built"
else
    echo "⚠️  Hub image not found. Run 'make build-hub'"
fi
echo ""

# Test 6: User Containers (if any)
echo "👥 Test 6: User Containers"
USER_CONTAINERS=$(docker ps --filter "name=jupyter-" --format "{{.Names}}" | wc -l)
if [ "$USER_CONTAINERS" -gt 0 ]; then
    echo "✅ Found $USER_CONTAINERS user container(s)"
    docker ps --filter "name=jupyter-" --format "  - {{.Names}} ({{.Status}})"
else
    echo "ℹ️  No user containers running (normal if no users spawned)"
fi
echo ""

# Test 7: Disk Space
echo "💾 Test 7: Disk Space"
DISK_AVAIL=$(df -h / | tail -1 | awk '{print $4}')
echo "Available disk space: $DISK_AVAIL"
if df -h / | tail -1 | grep -qE "[0-9]+G"; then
    echo "✅ Sufficient disk space"
else
    echo "⚠️  Low disk space"
fi
echo ""

echo "====================================="
echo "✅ Quick tests complete!"
echo "====================================="
echo ""
echo "Next steps:"
echo "  1. Access https://localhost and create a user"
echo "  2. Spawn a notebook and run welcome.ipynb"
echo "  3. Run full test suite (see TESTING_GUIDE.md)"
echo ""

