#!/bin/bash
# Mini-Colab Host Setup Script
# Run this once on your Ubuntu host before starting services

set -e

echo "====================================="
echo "Mini-Colab Host Setup"
echo "====================================="

# Check if running as root or with sudo
if [ "$EUID" -eq 0 ]; then 
    echo "⚠️  Please run as normal user (we'll use sudo where needed)"
    exit 1
fi

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/hub-db
mkdir -p data/minio-data
mkdir -p data/user-homes
mkdir -p certs

# Generate .env if not exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp env.template .env
    
    # Generate random crypt key
    CRYPT_KEY=$(openssl rand -hex 32)
    sed -i "s/JUPYTERHUB_CRYPT_KEY=.*/JUPYTERHUB_CRYPT_KEY=${CRYPT_KEY}/" .env
    echo "✅ Generated JupyterHub crypt key"
fi

# Generate self-signed certificates if not exist
if [ ! -f certs/cert.crt ] || [ ! -f certs/cert.key ]; then
    echo "🔐 Generating self-signed TLS certificates..."
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout certs/cert.key -out certs/cert.crt \
        -subj "/C=US/ST=State/L=City/O=MiniColab/CN=localhost" \
        2>/dev/null
    echo "✅ Certificates created in certs/"
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first:"
    echo "   curl -fsSL https://get.docker.com | sh"
    echo "   sudo usermod -aG docker $USER"
    exit 1
fi

# Check Docker Compose
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first:"
    echo "   curl -fsSL https://get.docker.com | sh"
    echo "   sudo usermod -aG docker $USER"
    exit 1
fi

# Check if docker compose is available (built-in or plugin)
if docker compose version &> /dev/null; then
    echo "✅ Docker Compose found (built-in)"
elif command -v docker-compose &> /dev/null; then
    echo "✅ Docker Compose found (standalone)"
else
    echo "❌ Docker Compose not found. Please install it:"
    echo "   sudo apt-get update && sudo apt-get install docker-compose-plugin"
    exit 1
fi

echo "✅ Docker and Docker Compose found"

# Check if user is in docker group
if ! groups $USER | grep -q docker; then
    echo "⚠️  Adding $USER to docker group..."
    sudo usermod -aG docker $USER
    echo "⚠️  Please log out and back in for group changes to take effect"
fi

# Check for NVIDIA GPU (optional)
if command -v nvidia-smi &> /dev/null; then
    echo "✅ NVIDIA GPU detected"
    
    # Check for nvidia-container-toolkit
    if ! docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi &> /dev/null; then
        echo "⚠️  nvidia-container-toolkit not properly configured"
        echo "   Install with:"
        echo "   distribution=\$(. /etc/os-release;echo \$ID\$VERSION_ID)"
        echo "   curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg"
        echo "   curl -s -L https://nvidia.github.io/libnvidia-container/\$distribution/libnvidia-container.list | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list"
        echo "   sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit"
        echo "   sudo nvidia-ctk runtime configure --runtime=docker"
        echo "   sudo systemctl restart docker"
    else
        echo "✅ nvidia-container-toolkit working"
    fi
else
    echo "ℹ️  No NVIDIA GPU detected (CPU-only mode)"
fi

# Set permissions
echo "🔧 Setting permissions..."
chmod 700 certs/cert.key 2>/dev/null || true
chmod 644 certs/cert.crt 2>/dev/null || true

echo ""
echo "====================================="
echo "✅ Setup Complete!"
echo "====================================="
echo ""
echo "Next steps:"
echo "  1. Build images:"
echo "     docker-compose build hub"
echo "     docker build -t minicolab/datascience:latest images/base-cpu/"
echo ""
echo "  2. Start services:"
echo "     docker-compose up -d"
echo ""
echo "  3. Access JupyterHub:"
echo "     https://localhost (accept self-signed cert warning)"
echo ""
echo "  4. Create first user via UI or admin panel"
echo ""
