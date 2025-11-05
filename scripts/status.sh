#!/bin/bash
# Check status of Mini-Colab services

echo "====================================="
echo "Mini-Colab Status"
echo "====================================="
echo ""

# Check if services are running
echo "📊 Service Status:"
docker-compose ps

echo ""
echo "🌐 Access Points:"
echo "  JupyterHub:    https://localhost"
echo "  Traefik:       http://localhost:8080"
echo "  MinIO Console: http://localhost:9001"

echo ""
echo "🐳 Running User Containers:"
docker ps --filter "name=jupyter-" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "💾 Disk Usage:"
du -sh data/* 2>/dev/null || echo "  No data yet"

echo ""
echo "📦 Docker Volumes:"
docker volume ls | grep -E "home-|minicolab" || echo "  No user volumes yet"

echo ""
