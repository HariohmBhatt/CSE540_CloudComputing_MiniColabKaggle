-- Mini-Colab PostgreSQL Database Initialization
-- This script runs when the PostgreSQL container starts for the first time

-- Create the JupyterHub database if it doesn't exist
-- (This is handled by POSTGRES_DB environment variable, but we can add additional setup here)

-- Create a dedicated user for JupyterHub operations
-- The admin user is already created via environment variables

-- Optional: Create additional schemas or tables if needed
-- JupyterHub will create its own tables automatically

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE minicolab TO minicolab_admin;

-- Create a readonly user for monitoring (optional)
-- CREATE USER minicolab_readonly WITH PASSWORD 'readonly_password';
-- GRANT CONNECT ON DATABASE minicolab TO minicolab_readonly;
-- GRANT USAGE ON SCHEMA public TO minicolab_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO minicolab_readonly;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO minicolab_readonly;
