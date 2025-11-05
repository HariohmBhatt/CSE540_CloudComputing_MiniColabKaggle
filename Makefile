# Mini-Colab Makefile
# Convenience commands for managing the platform

.PHONY: help setup build start stop restart logs status clean reset test

# Default target
help:
	@echo "Mini-Colab Management Commands"
	@echo "================================"
	@echo ""
	@echo "Setup & Build:"
	@echo "  make setup      - Initial host setup (certs, dirs, .env)"
	@echo "  make setup-admin - Setup admin user (admin/admin123!)"
	@echo "  make build      - Build all images"
	@echo "  make build-hub  - Build JupyterHub only"
	@echo "  make build-nb   - Build notebook image only"
	@echo ""
	@echo "Operations:"
	@echo "  make start      - Start all services"
	@echo "  make stop       - Stop all services"
	@echo "  make restart    - Restart all services"
	@echo "  make status     - Show service status"
	@echo ""
	@echo "Debugging:"
	@echo "  make logs       - Follow all logs"
	@echo "  make logs-hub   - Follow JupyterHub logs"
	@echo "  make logs-minio - Follow MinIO logs"
	@echo "  make shell-hub  - Shell into Hub container"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean      - Stop and remove containers"
	@echo "  make reset      - Full reset (⚠️  deletes all data)"
	@echo ""
	@echo "Testing:"
	@echo "  make test       - Run quick test suite"
	@echo ""

# Setup
setup:
	@echo "🔧 Running host setup..."
	@chmod +x scripts/*.sh
	@./scripts/setup-host.sh

setup-admin:
	@echo "👤 Setting up admin user..."
	@./scripts/setup-admin-user.py
	@echo "✅ Admin user created/updated!"
	@echo "   Username: admin"
	@echo "   Password: admin123!"
	@echo ""
	@echo "🔗 Access URLs:"
	@echo "   Dashboard: https://localhost"
	@echo "   JupyterHub: https://localhost/hub"

# Build targets
build: build-hub build-nb build-frontend

build-hub:
	@echo "🏗️  Building JupyterHub..."
	docker compose build hub

build-nb:
	@echo "🏗️  Building notebook image..."
	docker build -t minicolab/datascience:latest images/base-cpu/

build-frontend:
	@echo "🏗️  Building frontend services..."
	docker compose build api frontend

# Service management
start:
	@echo "🚀 Starting services..."
	docker compose up -d
	@echo ""
	@echo "👤 Setting up admin user..."
	@sleep 3  # Wait for services to be ready
	@./scripts/setup-admin-user.py || echo "⚠️  Admin setup failed (services may still be starting)"
	@echo ""
	@echo "✅ Services started!"
	@echo "   Dashboard:  https://localhost"
	@echo "   JupyterHub: https://localhost/hub"
	@echo "   MinIO:      http://localhost:9001"
	@echo ""
	@echo "🔐 Login Credentials:"
	@echo "   Username: admin"
	@echo "   Password: admin123!"
	@make status

stop:
	@echo "🛑 Stopping services..."
	docker compose down

restart:
	@echo "🔄 Restarting services..."
	docker compose restart

status:
	@./scripts/status.sh

# Logs
logs:
	docker compose logs -f

logs-hub:
	docker compose logs -f hub

logs-api:
	docker compose logs -f api

logs-frontend:
	docker compose logs -f frontend

logs-minio:
	docker compose logs -f minio

logs-traefik:
	docker compose logs -f traefik

# Debugging
shell-hub:
	docker exec -it jupyterhub bash

shell-minio:
	docker exec -it minio sh

ps:
	@docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Maintenance
clean:
	@echo "🧹 Cleaning up..."
	docker compose down
	@echo "✅ Containers stopped and removed"

reset:
	@echo "⚠️  WARNING: This will delete ALL data!"
	@echo -n "Are you sure? [y/N] " && read ans && [ $${ans:-N} = y ]
	@echo "🗑️  Resetting everything..."
	docker compose down -v
	rm -rf data/
	@echo "✅ Reset complete. Run 'make setup && make build && make start'"

# Development
dev-rebuild:
	@echo "🔄 Quick rebuild for development..."
	docker compose build hub
	docker compose restart hub
	@echo "✅ Hub rebuilt and restarted"

# Pre-pull images
pull-images:
	@echo "⬇️  Pre-pulling base images..."
	docker pull jupyter/scipy-notebook:python-3.11
	docker pull jupyterhub/jupyterhub:4.0
	docker pull traefik:v2.10
	docker pull minio/minio:latest

# Testing
test:
	@echo "🧪 Running quick test suite..."
	@./scripts/test-quick.sh
