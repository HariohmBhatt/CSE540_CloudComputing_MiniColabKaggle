# Mini-Colab Platform — Quick Prototype

A lightweight, self-hosted JupyterLab platform with on-demand compute selection.

## 🚀 Quick Start

### Prerequisites

- Ubuntu 20.04+ with Docker & Docker Compose installed
- NVIDIA GPU + nvidia-container-toolkit (optional, for GPU profiles)
- Ports 443, 8000, 9000, 9001 available

### 1. Clone and Setup

```bash
git clone <your-repo-url> mini-colab
cd mini-colab

# Copy and configure environment variables
cp .env.example .env
# Edit .env if needed (defaults work for prototype)
```

### 2. Generate Self-Signed Certificates

```bash
mkdir -p certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/cert.key -out certs/cert.crt \
  -subj "/C=US/ST=State/L=City/O=MiniColab/CN=localhost"
```

### 3. Setup Frontend Dependencies

```bash
# Install Node.js and npm (required for frontend)
sudo apt update && sudo apt install -y nodejs npm

# Generate frontend dependencies
./scripts/setup-frontend.sh
```

### 4. Build Images

```bash
# Build all services (including frontend)
make build

# Or build individually:
docker-compose build hub
docker-compose build api frontend
docker build -t minicolab/datascience:latest images/base-cpu/
```

### 5. Start Services

```bash
docker-compose up -d
```

### 6. Access the Platform

- **Mini-Colab Dashboard**: https://localhost (accept self-signed cert warning)
- **JupyterHub Admin**: https://localhost/hub (for direct access and admin panel)
- **MinIO Console**: http://localhost:9001

### 7. Login with Test Users

Default users (password = `test123`):
- `admin` - Administrator
- `instructor` - Instructor role
- `alice` - Student
- `bob` - Student

## 🎛️ Features in Prototype

✅ **User Dashboard**: Modern React frontend for notebook management  
✅ **Compute Selection**: Choose CPU cores, RAM, and storage at spawn  
✅ **Persistent Storage**: Per-user Docker volumes  
✅ **MinIO S3**: Upload artifacts and datasets  
✅ **Resource Limits**: Enforced via Docker constraints  
✅ **Multi-user**: Isolated containers per user  
✅ **Consumption Tracking**: Real-time resource usage monitoring  

## 📊 Using the Platform

### Dashboard Workflow (Recommended)

1. **Login** at https://localhost to access the Mini-Colab Dashboard
2. **View Consumption**: See your current resource usage and notebook status
3. **Start Notebook**: Click "Start Notebook" to launch your environment
4. **Monitor Resources**: Track CPU, memory, and storage usage in real-time
5. **Open Notebook**: Click "Open" to access your JupyterLab environment
6. **Stop Notebook**: Click "Stop" when finished to free up resources

### Direct JupyterHub Access

For advanced users or administrators:
- Access https://localhost/hub for direct JupyterHub interface
- Select compute resources during spawn
- Use the admin panel at https://localhost/hub/admin

### Using MinIO from Notebooks

```python
import boto3
s3 = boto3.client('s3',
    endpoint_url='http://minio:9000',
    aws_access_key_id='minioadmin',
    aws_secret_access_key='minioadmin123')
s3.upload_file('myfile.csv', 'user-artifacts', 'myfile.csv')
```

## 🔧 Management

### View Running Containers
```bash
docker ps
```

### View Logs
```bash
docker-compose logs -f hub      # JupyterHub logs
docker-compose logs -f minio    # MinIO logs
```

### Stop Services
```bash
docker-compose down
```

### Add New Users
```bash
# Access hub container
docker exec -it jupyterhub bash
# Inside container:
python3 -c "from jupyterhub.auth import PAMAuthenticator; \
  from nativeauthenticator import NativeAuthenticator; \
  # Use admin panel to add users via UI"
```

Or use the admin panel at: https://localhost/hub/admin

## 📁 Directory Structure

```
mini-colab/
├── docker-compose.yml          # Orchestration
├── .env                        # Environment config
├── certs/                      # TLS certificates
├── hub/
│   ├── Dockerfile
│   ├── jupyterhub_config.py    # Main config with compute selection
│   └── requirements.txt
├── images/
│   └── base-cpu/
│       └── Dockerfile          # Notebook image
├── scripts/
│   ├── setup-host.sh           # Host preparation
│   └── create-users.sh         # User management
└── data/                       # Created at runtime
    ├── hub-db/                 # SQLite database
    ├── user-homes/             # Per-user volumes
    └── minio-data/             # Object storage
```

## 🎯 Next Steps (Beyond Prototype)

- [ ] Add GPU profile and image
- [ ] Implement XFS project quotas for storage
- [ ] Add Prometheus + Grafana monitoring
- [ ] Build share service (FastAPI) for notebook sharing
- [ ] Integrate Keycloak for SSO
- [ ] Migrate to Postgres
- [ ] Add team workspaces
- [ ] Deploy to k3s cluster

## 🐛 Troubleshooting

### Container won't spawn
```bash
docker logs jupyterhub
# Check for spawner errors
```

### Port conflicts
```bash
# Check what's using the ports
sudo netstat -tlnp | grep -E '443|8000|9000|9001'
```

### Reset everything
```bash
docker-compose down -v
rm -rf data/
# Re-run steps 2-4
```

## 📚 References

- [JupyterHub Docs](https://jupyterhub.readthedocs.io/)
- [DockerSpawner](https://github.com/jupyterhub/dockerspawner)
- [MinIO Docs](https://min.io/docs/minio/linux/index.html)

---

**Status**: Quick Prototype v0.1  
**Updated**: October 2025
