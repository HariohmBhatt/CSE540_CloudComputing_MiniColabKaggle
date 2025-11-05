#!/bin/bash
# Build the custom user notebook image with MinIO access

echo "🏗️  Building custom user notebook image..."

# Build the user notebook image
docker compose --profile build build user-notebook

# Tag it for use by JupyterHub
docker tag project_cloud-user-notebook:latest project_cloud-user-notebook

echo "✅ Custom user notebook image built successfully!"
echo "📋 Image includes:"
echo "   • MinIO client (mc)"
echo "   • boto3 and minio Python libraries"
echo "   • Enhanced data science packages"
echo "   • Automatic MinIO dataset synchronization"
echo "   • Welcome notebook with usage instructions"
echo ""
echo "🚀 Ready for user deployment!"
