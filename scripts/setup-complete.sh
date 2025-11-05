#!/bin/bash
# Complete Setup Script for Mini-Colab
# This will install Docker, set permissions, and prepare everything

set -e

echo "=========================================="
echo "Mini-Colab Complete Setup"
echo "=========================================="
echo ""

# Check if running with sudo privileges
if [ "$EUID" -eq 0 ]; then 
    echo "⚠️  Please run as normal user (we'll use sudo where needed)"
    exit 1
fi

# Step 1: Install curl if missing
if ! command -v curl &> /dev/null; then
    echo "📦 Installing curl..."
    sudo apt-get update
    sudo apt-get install -y curl
fi

# Step 2: Install Docker
if ! command -v docker &> /dev/null; then
    echo "🐳 Installing Docker..."
    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    sudo sh /tmp/get-docker.sh
    sudo rm /tmp/get-docker.sh
    echo "✅ Docker installed"
else
    echo "✅ Docker already installed: $(docker --version)"
fi

# Step 3: Install Docker Compose plugin if missing
if ! docker compose version &> /dev/null; then
    echo "📦 Installing Docker Compose plugin..."
    sudo apt-get update
    sudo apt-get install -y docker-compose-plugin
    echo "✅ Docker Compose plugin installed"
else
    echo "✅ Docker Compose already installed: $(docker compose version)"
fi

# Step 4: Add user to docker group
if ! groups $USER | grep -q docker; then
    echo "👤 Adding $USER to docker group..."
    sudo usermod -aG docker $USER
    echo ""
    echo "⚠️  IMPORTANT: You need to log out and log back in for docker group changes to take effect!"
    echo "   After logging back in, run: ./scripts/setup-complete.sh --continue"
    echo ""
    exit 0
fi

# Step 5: Verify Docker works (if we get here, user is in docker group or ran with new session)
echo "🔍 Verifying Docker access..."
if docker ps &> /dev/null; then
    echo "✅ Docker is accessible"
else
    echo "❌ Docker not accessible. Try logging out and back in, then run:"
    echo "   docker ps"
    echo "   If it still doesn't work, you may need to restart your session"
    exit 1
fi

# Step 6: Run the original setup script
echo ""
echo "📋 Running initial setup (directories, certs, .env)..."
cd "$(dirname "$0")/.."
./scripts/setup-host.sh

echo ""
echo "=========================================="
echo "✅ Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Build images:"
echo "     make build"
echo "     (or manually: docker compose build hub && docker build -t minicolab/datascience:latest images/base-cpu/)"
echo ""
echo "  2. Start services:"
echo "     make start"
echo "     (or: docker compose up -d)"
echo ""
echo "  3. Access JupyterHub:"
echo "     https://localhost"
echo ""
echo "  4. Check status:"
echo "     make status"
echo ""

