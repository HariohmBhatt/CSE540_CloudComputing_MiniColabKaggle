#!/usr/bin/env python3
"""
Mini-Colab Admin User Setup Script
Creates the initial admin user for the system since signup is disabled.
"""

import requests
import sys
import os
from pathlib import Path

# Configuration
JUPYTERHUB_URL = "https://localhost"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123!"  # Change this to a secure password

def create_admin_user():
    """Create the admin user in JupyterHub"""

    try:
        # First, try to authenticate as admin to see if user exists
        response = requests.post(
            f"{JUPYTERHUB_URL}/hub/login",
            data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
            allow_redirects=False,
            timeout=10,
            verify=False  # Skip SSL verification for self-signed certificate
        )

        if response.status_code == 302:
            print(f"✅ Admin user '{ADMIN_USERNAME}' already exists and can authenticate")
            return True

        # If we get here, either user doesn't exist or password is wrong
        print(f"⚠️  Admin user '{ADMIN_USERNAME}' not found or wrong password")

        # For NativeAuthenticator, we need to create the user through the admin interface
        # This requires being logged in as an existing admin user, which creates a chicken-and-egg problem
        # For initial setup, we'll use the database directly

        print("📝 To create the initial admin user:")
        print("1. Start the services: make start")
        print("2. Access JupyterHub directly: https://localhost/hub")
        print("3. The admin user will be auto-created on first login")
        print("4. Go to https://localhost/hub/admin to authorize the admin user")
        print(f"5. Use username: {ADMIN_USERNAME}, password: {ADMIN_PASSWORD}")

        return False

    except requests.RequestException as e:
        print(f"❌ Error connecting to JupyterHub: {e}")
        print("Make sure JupyterHub is running: make start")
        return False

def main():
    print("🔧 Mini-Colab Admin User Setup")
    print("=" * 40)

    if create_admin_user():
        print("\n✅ Setup complete!")
        print(f"Admin user: {ADMIN_USERNAME}")
        print(f"Admin password: {ADMIN_PASSWORD}")
        print("\nNext steps:")
        print("1. Access the frontend: https://localhost")
        print("2. Login with admin credentials")
        print("3. Create additional users via admin panel: https://localhost/hub/admin")
    else:
        print("\nℹ️  Please complete the manual setup steps above")

if __name__ == "__main__":
    main()
