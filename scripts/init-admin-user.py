#!/usr/bin/env python3
"""
Initialize Admin User in PostgreSQL Database
Creates the admin user directly in the JupyterHub database
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt

# Database configuration
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "minicolab")
DB_USER = os.getenv("POSTGRES_USER", "minicolab_admin")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "secure_postgres_password_2025!")

def create_admin_user():
    """Create admin user in database"""
    try:
        # Connect to database
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor
        )
        cursor = conn.cursor()

        # Check if admin user already exists
        cursor.execute("SELECT name FROM users WHERE name = %s", ("admin",))
        existing_user = cursor.fetchone()

        if existing_user:
            print("✅ Admin user already exists")
            cursor.close()
            conn.close()
            return True

        # Create admin user with hashed password
        # For simplicity, we'll use a simple hash. In production, use proper bcrypt
        password = "admin123!"
        # Simple hash for now - in production, use bcrypt properly
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        # Insert admin user
        cursor.execute("""
            INSERT INTO users (name, encrypted_password, admin, created, last_activity)
            VALUES (%s, %s, %s, NOW(), NOW())
        """, ("admin", hashed_password, True))

        conn.commit()
        cursor.close()
        conn.close()

        print("✅ Admin user created successfully")
        print(f"   Username: admin")
        print(f"   Password: {password}")
        return True

    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        return False

def main():
    print("🔧 Mini-Colab Admin User Database Initialization")
    print("=" * 50)

    if create_admin_user():
        print("\n✅ Setup complete!")
        print("You can now login to the frontend with:")
        print("Username: admin")
        print("Password: admin123!")
    else:
        print("\n❌ Setup failed. Check database connection and try again.")

if __name__ == "__main__":
    main()
