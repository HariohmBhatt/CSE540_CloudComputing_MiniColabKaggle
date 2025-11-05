# 🚀 Setup Guide for Your System

This guide will help you set up the Mini-Colab platform on your Ubuntu system.

## ✅ System Check

Your system is **compatible**:
- ✅ Ubuntu 22.04 (Linux 6.8.0-40-generic)
- ✅ 183GB disk space available
- ✅ 15GB RAM (9.9GB available)
- ✅ Ports 443, 8000, 9000, 9001 are free

## 📋 Prerequisites

You need to install:
- Docker (container runtime)
- Docker Compose (orchestration)
- curl (for downloading Docker)

## 🎯 Quick Setup (5-10 minutes)

### Step 1: Run the Complete Setup Script

```bash
cd /media/hariohm/DRIVE/Hariohm/AU/CSE540/PROJECT_Cloud
./scripts/setup-complete.sh
```

This script will:
1. Install curl if needed
2. Install Docker
3. Install Docker Compose
4. Add your user to the docker group
5. Run initial setup (directories, certificates, .env file)

**Important:** If the script asks you to log out and back in, do so, then run the script again.

### Step 2: Build Docker Images

```bash
# Using Makefile (recommended)
make build

# Or manually:
docker compose build hub
docker build -t minicolab/datascience:latest images/base-cpu/
```

This will take 5-10 minutes the first time (downloads base images).

### Step 3: Start Services

```bash
# Using Makefile (recommended)
make start

# Or manually:
docker compose up -d
```

### Step 4: Verify Everything is Running

```bash
# Check status
make status

# Or manually:
docker ps
```

You should see:
- `jupyterhub` - JupyterHub container
- `traefik` - Reverse proxy
- `minio` - Object storage

### Step 5: Access the Platform

1. **Open browser:** https://localhost
2. **Accept self-signed certificate warning** (this is normal)
3. **Sign up** for your first user account
4. **Select resources** when spawning (2 cores, 8GB RAM recommended)
5. **Wait 30-60 seconds** for container to start
6. **JupyterLab opens!** 🎉

## 🔧 Manual Installation (if script fails)

If the automated script doesn't work, follow these steps:

### Install Docker

```bash
# Update package list
sudo apt-get update

# Install prerequisites
sudo apt-get install -y \
    ca-certificates \
    curl \
    gnupg \
    lsb-release

# Add Docker's official GPG key
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Set up Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

### Add User to Docker Group

```bash
# Add your user to docker group
sudo usermod -aG docker $USER

# Log out and log back in for changes to take effect
```

After logging back in, verify:
```bash
docker ps  # Should work without sudo
```

### Run Initial Setup

```bash
cd /media/hariohm/DRIVE/Hariohm/AU/CSE540/PROJECT_Cloud
chmod +x scripts/*.sh
./scripts/setup-host.sh
```

## 📊 What Gets Installed

### Docker Images (downloaded automatically):
- `jupyterhub/jupyterhub:4.0` - Hub orchestrator
- `jupyter/scipy-notebook:python-3.11` - Base notebook image
- `traefik:v2.10` - Reverse proxy
- `minio/minio:latest` - Object storage

### Built Images:
- `minicolab/datascience:latest` - Your custom notebook image

### Directories Created:
- `data/hub-db/` - JupyterHub database
- `data/minio-data/` - Object storage buckets
- `data/user-homes/` - User home directories (future)
- `certs/` - TLS certificates

## 🐛 Troubleshooting

### Issue: "Permission denied" on Docker

```bash
# Make sure you're in docker group
groups | grep docker

# If not, add yourself
sudo usermod -aG docker $USER
# Log out and back in
```

### Issue: Port already in use

```bash
# Check what's using the port
sudo netstat -tlnp | grep -E ':(443|8000|9000|9001)'

# Stop conflicting service
sudo systemctl stop apache2  # or nginx, or whatever is running
```

### Issue: Can't access https://localhost

1. Make sure services are running: `docker ps`
2. Check Traefik logs: `docker logs traefik`
3. Try http://localhost:8000 directly (bypass Traefik)
4. Check firewall: `sudo ufw status`

### Issue: Container won't spawn

```bash
# Check Hub logs
docker logs jupyterhub

# Verify image exists
docker images | grep minicolab

# Check Docker daemon
sudo systemctl status docker
```

## ✅ Verification Checklist

After setup, verify:

- [ ] Docker installed: `docker --version`
- [ ] Docker Compose installed: `docker compose version`
- [ ] Can run Docker without sudo: `docker ps`
- [ ] Services running: `docker ps` shows jupyterhub, traefik, minio
- [ ] Can access https://localhost
- [ ] Can create user and login
- [ ] Can spawn notebook container
- [ ] Welcome notebook runs successfully
- [ ] MinIO accessible at http://localhost:9001

## 📚 Next Steps

Once setup is complete:

1. **Create test users** via the signup page
2. **Try spawning notebooks** with different resource selections
3. **Upload data to MinIO** from notebooks
4. **Check resource limits** work correctly
5. **Read the documentation** in PROJECT_STATUS.md

## 🆘 Getting Help

If you encounter issues:

1. Check logs: `make logs-hub` or `docker logs jupyterhub`
2. Check status: `make status`
3. Review documentation in `README.md` and `QUICKSTART.md`
4. Check JupyterHub documentation: https://jupyterhub.readthedocs.io/

## 🎉 Success!

Once you can:
- Access https://localhost
- Login and spawn a notebook
- Run the welcome notebook successfully

**Congratulations! Your Mini-Colab platform is ready to use!**

