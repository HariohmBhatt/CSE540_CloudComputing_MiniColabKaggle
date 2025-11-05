#!/bin/bash
# Create test users for Mini-Colab
# This script helps create initial users via the Hub's admin interface

set -e

CONTAINER_NAME="jupyterhub"

echo "====================================="
echo "Mini-Colab User Management"
echo "====================================="

if ! docker ps | grep -q $CONTAINER_NAME; then
    echo "❌ JupyterHub container is not running"
    echo "   Start it with: docker-compose up -d"
    exit 1
fi

echo ""
echo "To create test users, you have two options:"
echo ""
echo "1. Via Admin Panel (Recommended):"
echo "   - Login as 'admin' at https://localhost"
echo "   - Go to https://localhost/hub/admin"
echo "   - Click 'Add Users' and create accounts"
echo ""
echo "2. Via Container Shell:"
echo "   docker exec -it jupyterhub bash"
echo "   # Then run Python commands to add users"
echo ""
echo "For the prototype, use these test accounts:"
echo "  - Username: admin    (password: test123) - Administrator"
echo "  - Username: alice    (password: test123) - Student"  
echo "  - Username: bob      (password: test123) - Student"
echo "  - Username: instructor (password: test123) - Instructor"
echo ""
echo "Note: With NativeAuthenticator, users can self-signup at:"
echo "      https://localhost/hub/signup"
echo "      (then admin must authorize them in admin panel)"
echo ""
