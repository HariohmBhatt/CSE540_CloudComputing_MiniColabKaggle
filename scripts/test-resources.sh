#!/bin/bash
# Test JupyterHub resource limits for spawned containers
# Usage: ./test-resources.sh <username>

if [ $# -eq 0 ]; then
    echo "Usage: $0 <username>"
    echo "Example: $0 demo"
    exit 1
fi

USERNAME=$1
CONTAINER_NAME="jupyter-${USERNAME}"

echo "🔍 Testing resource limits for user: $USERNAME"
echo "Container name: $CONTAINER_NAME"
echo "=========================================="

# Check if container exists
if ! docker ps -a --format 'table {{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "❌ Container $CONTAINER_NAME not found!"
    exit 1
fi

echo ""
echo "1. 🖥️  CPU Limits (Expected: 2 cores):"
CPU_PERIOD=$(docker inspect $CONTAINER_NAME --format='{{.HostConfig.CpuPeriod}}')
CPU_QUOTA=$(docker inspect $CONTAINER_NAME --format='{{.HostConfig.CpuQuota}}')
if [ "$CPU_PERIOD" = "100000" ] && [ "$CPU_QUOTA" = "200000" ]; then
    echo "✅ PASS: CPU Period=$CPU_PERIOD, CPU Quota=$CPU_QUOTA (2 cores)"
else
    echo "❌ FAIL: CPU Period=$CPU_PERIOD, CPU Quota=$CPU_QUOTA (Expected: 100000, 200000)"
fi

echo ""
echo "2. 🧠 Memory Limits (Expected: 8GB):"
MEM_LIMIT=$(docker inspect $CONTAINER_NAME --format='{{.HostConfig.Memory}}')
EXPECTED_MEM=$((8*1024*1024*1024))  # 8GB in bytes
if [ "$MEM_LIMIT" = "$EXPECTED_MEM" ]; then
    echo "✅ PASS: Memory limit = $((MEM_LIMIT/1024/1024/1024))GB"
else
    echo "❌ FAIL: Memory limit = $((MEM_LIMIT/1024/1024/1024))GB (Expected: 8GB)"
fi

echo ""
echo "3. 💾 Storage Volume (Expected: 10GB home directory):"
VOLUME_NAME="home-${USERNAME}"
if docker volume ls --format '{{.Name}}' | grep -q "^${VOLUME_NAME}$"; then
    echo "✅ PASS: Volume '$VOLUME_NAME' exists"

    # Check volume size (advisory limit)
    VOLUME_SIZE=$(docker run --rm -v $VOLUME_NAME:/data alpine df -h /data | tail -1 | awk '{print $2}')
    echo "📊 Volume reported size: $VOLUME_SIZE"

    # Check environment variable
    HOME_QUOTA=$(docker exec $CONTAINER_NAME env | grep HOME_QUOTA_GB | cut -d'=' -f2)
    if [ "$HOME_QUOTA" = "10" ]; then
        echo "✅ PASS: HOME_QUOTA_GB = ${HOME_QUOTA}GB (advisory)"
    else
        echo "❌ FAIL: HOME_QUOTA_GB = $HOME_QUOTA (Expected: 10)"
    fi
else
    echo "❌ FAIL: Volume '$VOLUME_NAME' not found"
fi

echo ""
echo "4. 🔧 Environment Variables:"
GRANTED_CPU=$(docker exec $CONTAINER_NAME env | grep GRANTED_CPU | cut -d'=' -f2)
GRANTED_MEM=$(docker exec $CONTAINER_NAME env | grep GRANTED_MEMORY_GB | cut -d'=' -f2)
if [ "$GRANTED_CPU" = "2" ] && [ "$GRANTED_MEM" = "8" ]; then
    echo "✅ PASS: GRANTED_CPU=${GRANTED_CPU}, GRANTED_MEMORY_GB=${GRANTED_MEM}"
else
    echo "❌ FAIL: GRANTED_CPU=${GRANTED_CPU}, GRANTED_MEMORY_GB=${GRANTED_MEM} (Expected: 2, 8)"
fi

echo ""
echo "5. 📊 Runtime Stats:"
docker stats --no-stream $CONTAINER_NAME

echo ""
echo "=========================================="
echo "🎯 Test completed for user: $USERNAME"
