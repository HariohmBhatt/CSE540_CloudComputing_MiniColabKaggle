# 🚀 Mini-Colab Platform Dependencies

This document lists all the dependencies and packages required to run the Mini-Colab platform on a new device.

## 📋 System Requirements

### Hardware Requirements
- **OS**: Ubuntu 20.04+ (or compatible Linux distribution)
- **RAM**: Minimum 8GB, Recommended 16GB+
- **Disk**: Minimum 20GB free space
- **CPU**: 2+ cores recommended
- **Network**: Ports 443, 8000, 9000, 9001 must be available

### Optional Hardware
- **GPU**: NVIDIA GPU (optional, for GPU-enabled notebooks)
  - Requires nvidia-container-toolkit for GPU support

---

## 📦 System Packages to Install

### Essential Packages (Required)
These are installed automatically by `scripts/setup-complete.sh`:

```bash
# Core system packages
ca-certificates \
curl \
gnupg \
lsb-release \
openssl

# Docker dependencies
docker-ce \
docker-ce-cli \
containerd.io \
docker-buildx-plugin \
docker-compose-plugin
```

### Manual Installation Commands
If installing manually:

```bash
# Update package index
sudo apt-get update

# Install prerequisites
sudo apt-get install -y \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    openssl

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
rm get-docker.sh

# Install Docker Compose plugin
sudo apt-get install -y docker-compose-plugin

# Add user to docker group (logout/login required after)
sudo usermod -aG docker $USER
```

---

## 🐳 Docker Images (Automatically Downloaded/Built)

### Base Images (Pulled from Docker Hub)
```bash
# JupyterHub ecosystem
jupyterhub/jupyterhub:4.0
jupyter/scipy-notebook:python-3.11

# Infrastructure
traefik:v2.10
minio/minio:latest
minio/mc:latest
```

### Custom Images (Built Locally)
```bash
# JupyterHub hub container
# Built from: ./hub/Dockerfile

# User notebook container
# Built from: ./images/base-cpu/Dockerfile
# Tagged as: minicolab/datascience:latest
```

---

## 🐍 Python Packages (Inside Containers)

### Hub Container Requirements (`hub/requirements.txt`)
```python
jupyterhub==4.0.2
dockerspawner==12.1.0
jupyterhub-nativeauthenticator==1.2.0
oauthenticator==16.0.0
```

### Notebook Container Requirements
Based on `jupyter/scipy-notebook:python-3.11` plus customizations:
- **SciPy Stack**: NumPy, SciPy, Pandas, Matplotlib
- **Jupyter**: JupyterLab, Jupyter Notebook, IPython
- **Data Science**: scikit-learn, seaborn
- **MinIO Client**: boto3, minio
- **Additional**: requests, pillow, etc.

---

## 🔧 Optional Dependencies

### GPU Support (if you have NVIDIA GPU)
```bash
# NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#' | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

### Development Tools (Optional)
```bash
# Git (for cloning/updating)
sudo apt-get install -y git

# Make (for using Makefile commands)
sudo apt-get install -y make

# Text editor
sudo apt-get install -y vim nano
```

---

## 🌐 Network Requirements

### Required Open Ports
- **443** (HTTPS) - JupyterHub access via Traefik
- **8000** (HTTP) - JupyterHub internal port
- **8080** (HTTP) - Traefik dashboard (optional)
- **9000** (HTTP) - MinIO S3 API
- **9001** (HTTP) - MinIO Web Console

### Firewall Configuration
```bash
# Allow required ports (if using ufw)
sudo ufw allow 443
sudo ufw allow 8000
sudo ufw allow 9000
sudo ufw allow 9001
```

---

## 📁 Directory Structure Created

After setup, the following directories are created:
```
data/
├── hub-db/           # JupyterHub SQLite database
├── minio-data/       # MinIO object storage buckets
│   ├── user-artifacts/
│   ├── shared/
│   ├── datasets/
│   └── backups/
└── user-homes/       # Per-user persistent volumes (future)

certs/                # TLS certificates
├── cert.crt         # Self-signed certificate
└── cert.key         # Private key
```

---

## ⚙️ Environment Variables

### Default Configuration (`.env` file)
```bash
# JupyterHub
JUPYTERHUB_CRYPT_KEY=generate_me_with_openssl

# MinIO
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123

# Docker
DOCKER_NETWORK_NAME=minicolab-net
DOCKER_NOTEBOOK_IMAGE=project_cloud-user-notebook
```

---

## 🚀 Quick Setup Summary

### Automated Setup (Recommended)
```bash
# 1. Clone project
git clone <repo-url> mini-colab
cd mini-colab

# 2. Run complete setup
./scripts/setup-complete.sh
# (May require logout/login for docker group)

# 3. Build images
make build

# 4. Start services
make start

# 5. Access platform
# https://localhost
```

### Manual Verification
```bash
# Check installations
docker --version
docker compose version
groups | grep docker

# Check ports are free
sudo netstat -tlnp | grep -E ':(443|8000|9000|9001)'
```

---

## 🔍 Troubleshooting Dependencies

### Docker Issues
```bash
# Check Docker service
sudo systemctl status docker

# Test Docker access
docker ps

# Check Docker group membership
groups $USER
```

### Port Conflicts
```bash
# Find what's using ports
sudo netstat -tlnp | grep -E ':(443|8000|9000|9001)'

# Stop conflicting services
sudo systemctl stop apache2  # or nginx, etc.
```

### GPU Issues (if applicable)
```bash
# Test GPU access
nvidia-smi

# Test GPU in containers
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

---

## 📊 Resource Usage Estimates

### Disk Space
- **Docker Images**: ~5-8GB (base images)
- **MinIO Data**: Variable (user artifacts, datasets)
- **User Notebooks**: Variable (per-user storage quotas)

### Memory Usage
- **Base Services**: ~1-2GB
- **Per User Container**: 4-16GB (depending on selection)
- **Total**: 8GB+ recommended

### CPU Usage
- **Base Services**: 0.5-1 cores
- **Per User Container**: 1-4 cores (depending on selection)

---

## 🔄 Update Process

### Update Docker Images
```bash
# Pull latest base images
make pull-images

# Rebuild custom images
make build

# Restart services
make restart
```

### Update System Packages
```bash
# Update system
sudo apt-get update && sudo apt-get upgrade

# Update Docker
sudo apt-get update && sudo apt-get install docker-ce docker-compose-plugin
```

---

## 📚 References

- [Docker Installation](https://docs.docker.com/engine/install/ubuntu/)
- [JupyterHub Documentation](https://jupyterhub.readthedocs.io/)
- [MinIO Documentation](https://min.io/docs/minio/linux/index.html)
- [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)

---

**Last Updated**: November 2025
