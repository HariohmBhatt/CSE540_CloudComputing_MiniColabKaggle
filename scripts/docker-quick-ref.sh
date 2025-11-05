#!/bin/bash
# Docker Quick Reference for Mini-Colab
# Run with: ./docker-quick-ref.sh [command]

PROJECT_DIR="/home/hariohm/AU/Cloud/Project_Continue/PROJECT_Cloud"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

cd "$PROJECT_DIR" || exit 1

show_help() {
    echo -e "${BLUE}Mini-Colab Docker Quick Reference${NC}"
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  status     - Show service status"
    echo "  start      - Start all services"
    echo "  stop       - Stop all services"
    echo "  restart    - Restart all services"
    echo "  logs       - Show recent logs"
    echo "  monitor    - Real-time monitoring"
    echo "  clean      - Clean up stopped containers"
    echo "  backup     - Create backup"
    echo "  demo       - Prepare demo environment"
    echo "  help       - Show this help"
    echo ""
    echo "Examples:"
    echo "  $0 start    # Start the system"
    echo "  $0 status   # Check if everything is running"
    echo "  $0 logs     # View recent logs"
}

show_status() {
    echo -e "${BLUE}📊 Service Status${NC}"
    docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    echo ""
    echo -e "${YELLOW}🔍 Health Checks${NC}"
    echo "JupyterHub: $(curl -s http://localhost:8000/hub/api/info >/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}")"
    echo "MinIO: $(curl -s http://localhost:9000/minio/health/live >/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}")"
    echo "Traefik: $(curl -s http://localhost:8080 >/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}")"
}

start_services() {
    echo -e "${GREEN}🚀 Starting Mini-Colab services...${NC}"
    docker compose up -d

    echo -e "${YELLOW}⏳ Waiting for services to start...${NC}"
    sleep 5

    show_status
    echo ""
    echo -e "${GREEN}✅ Services started!${NC}"
    echo "Access URLs:"
    echo "  JupyterHub: https://localhost"
    echo "  MinIO Web: http://localhost:9001"
    echo "  MinIO API: http://localhost:9000"
}

stop_services() {
    echo -e "${RED}🛑 Stopping Mini-Colab services...${NC}"
    docker compose down
    echo -e "${GREEN}✅ Services stopped${NC}"
}

restart_services() {
    echo -e "${YELLOW}🔄 Restarting Mini-Colab services...${NC}"
    docker compose restart
    echo -e "${GREEN}✅ Services restarted${NC}"
}

show_logs() {
    echo -e "${BLUE}📋 Recent Logs${NC}"
    docker compose logs --tail=10
}

monitor_system() {
    echo -e "${BLUE}📊 Real-time Monitoring (Ctrl+C to exit)${NC}"
    docker stats
}

clean_system() {
    echo -e "${YELLOW}🧹 Cleaning up Docker system...${NC}"
    docker container prune -f
    docker image prune -f
    docker network prune -f
    echo -e "${GREEN}✅ Cleanup completed${NC}"
}

create_backup() {
    echo -e "${BLUE}💾 Creating Backup${NC}"
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_DIR="./backups"

    mkdir -p "$BACKUP_DIR"

    echo "Backing up JupyterHub data..."
    tar -czf "$BACKUP_DIR/backup-hub-$TIMESTAMP.tar.gz" ./data/hub-db/ 2>/dev/null || echo "No hub data to backup"

    echo "Backing up MinIO data..."
    tar -czf "$BACKUP_DIR/backup-minio-$TIMESTAMP.tar.gz" ./data/minio-data/ 2>/dev/null || echo "No minio data to backup"

    echo -e "${GREEN}✅ Backup created in $BACKUP_DIR${NC}"
    ls -la "$BACKUP_DIR"/backup-*$TIMESTAMP.tar.gz
}

prepare_demo() {
    echo -e "${BLUE}🎪 Preparing Demo Environment${NC}"
    if [ -f "./scripts/demo-prep.sh" ]; then
        ./scripts/demo-prep.sh
    else
        echo -e "${RED}❌ Demo preparation script not found${NC}"
        exit 1
    fi
}

case "${1:-help}" in
    "status")
        show_status
        ;;
    "start")
        start_services
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        restart_services
        ;;
    "logs")
        show_logs
        ;;
    "monitor")
        monitor_system
        ;;
    "clean")
        clean_system
        ;;
    "backup")
        create_backup
        ;;
    "demo")
        prepare_demo
        ;;
    "help"|*)
        show_help
        ;;
esac
