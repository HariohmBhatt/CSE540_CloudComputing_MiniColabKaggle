#!/bin/bash

# Mini-Colab Frontend Setup Script
# Generates package-lock.json for reproducible Docker builds

set -e

echo "🎨 Setting up Mini-Colab Frontend Dependencies"
echo "============================================="

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ npm is not installed. Please install Node.js and npm first:"
    echo "   sudo apt update && sudo apt install -y nodejs npm"
    exit 1
fi

echo "✅ npm found: $(npm --version)"

# Check if we're in the right directory
if [ ! -d "frontend/web" ]; then
    echo "❌ Error: frontend/web directory not found. Run this script from the project root."
    exit 1
fi

# Navigate to frontend directory
cd frontend/web

echo "📦 Installing frontend dependencies..."
echo "   This will generate package-lock.json for reproducible builds"

# Install dependencies (this creates package-lock.json)
npm install

echo ""
echo "✅ Frontend dependencies installed successfully!"
echo "   package-lock.json has been generated"
echo ""
echo "🚀 You can now build the frontend:"
echo "   make build-frontend"
echo ""
echo "📊 To start the full platform:"
echo "   make start"
