#!/bin/bash
# View logs for Mini-Colab services

SERVICE=${1:-hub}

case $SERVICE in
    hub|jupyterhub)
        docker-compose logs -f hub
        ;;
    minio)
        docker-compose logs -f minio
        ;;
    traefik)
        docker-compose logs -f traefik
        ;;
    notebook|notebooks)
        echo "📓 Listing user notebook containers:"
        docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Image}}" | grep -E "NAMES|jupyter-"
        echo ""
        echo "💡 To view logs for a specific notebook container, use:"
        echo "   docker logs <container-name>"
        echo "   Example: docker logs jupyter-username"
        ;;
    all)
        docker-compose logs -f
        ;;
    *)
        # Check if it's a container name (starts with jupyter-)
        if [[ "$SERVICE" =~ ^jupyter- ]]; then
            echo "📓 Viewing logs for notebook container: $SERVICE"
            docker logs -f "$SERVICE"
        else
            echo "Usage: $0 [hub|minio|traefik|notebook|all|<container-name>]"
            echo ""
            echo "View logs for a specific service:"
            echo "  ./scripts/logs.sh hub          - JupyterHub logs"
            echo "  ./scripts/logs.sh minio        - MinIO logs"
            echo "  ./scripts/logs.sh traefik      - Traefik logs"
            echo "  ./scripts/logs.sh notebook     - List notebook containers"
            echo "  ./scripts/logs.sh jupyter-<user> - View specific notebook logs"
            echo "  ./scripts/logs.sh all          - All services"
            exit 1
        fi
        ;;
esac
