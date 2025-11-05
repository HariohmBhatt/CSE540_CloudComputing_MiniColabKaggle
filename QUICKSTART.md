# 🚀 Mini-Colab Quick Start Guide

Get your platform running in **5 minutes**!

---

## Step 1: Prerequisites Check

On your **Ubuntu host**, verify:

```bash
# Check Docker
docker --version
docker compose version

# Check if you're in docker group
groups | grep docker

# Optional: Check GPU
nvidia-smi
```

---

## Step 2: Initial Setup

```bash
# Run setup script (creates directories, certs, .env)
chmod +x scripts/*.sh
./scripts/setup-host.sh
```

This will:
- Create `data/`, `certs/` directories
- Generate self-signed TLS certificates
- Create `.env` with random crypto key

---

## Step 3: Build Images

```bash
# Build JupyterHub container
docker compose build hub

# Build base notebook image
docker build -t minicolab/datascience:latest images/base-cpu/

# Verify images
docker images | grep minicolab
```

**Expected output:**
```
minicolab/datascience    latest    ...    ...    ...
```

---

## Step 4: Start Services

```bash
# Start all services in background
docker compose up -d

# Check status
docker compose ps
```

**Expected services running:**
- `jupyterhub` (hub)
- `traefik` (reverse proxy)
- `minio` (object storage)

---

## Step 5: Access & Create Users

### Access JupyterHub

1. Open browser: **https://localhost**
2. Accept self-signed certificate warning
3. Click **"Sign up"** to create first user

### Create Test Accounts

Sign up these users (or use admin panel):

| Username | Password | Role |
|----------|----------|------|
| admin | test123 | Administrator |
| alice | test123 | Student |
| bob | test123 | Student |

### Authorize Users (Admin)

1. Login as `admin`
2. Go to: https://localhost/hub/admin
3. Click **"Authorize"** next to each user
4. Users can now spawn servers!

---

## Step 6: Spawn Your First Notebook

1. **Login** with any authorized user
2. **Select Resources** on spawn page:
   - CPU: `2 cores` (recommended)
   - RAM: `8 GiB` (recommended)
   - Storage: `10 GiB`
3. Click **"Start"**
4. Wait ~30-60 seconds for container to spawn
5. **JupyterLab opens!** 🎉

### Try the Welcome Notebook

1. Open `welcome.ipynb` in the file browser
2. Run all cells (Shift+Enter)
3. Verify:
   - ✅ Resource allocation displayed
   - ✅ Libraries import successfully
   - ✅ Iris dataset visualization
   - ✅ MinIO S3 upload works

---

## Step 7: Test MinIO Console

1. Open: http://localhost:9001
2. Login:
   - **Username:** `minioadmin`
   - **Password:** `minioadmin123`
3. Browse buckets:
   - `user-artifacts` - see your test upload!
   - `shared` - for shared notebooks (future)
   - `datasets` - for common datasets
   - `backups` - for automated backups

---

## 📊 Verify Everything Works

### Check Running Containers
```bash
docker ps
```
Expected: `jupyterhub`, `traefik`, `minio`, plus `jupyter-<username>` containers

### View Logs
```bash
./scripts/logs.sh hub      # JupyterHub logs
./scripts/logs.sh minio    # MinIO logs
./scripts/status.sh        # Overall status
```

### Test Compute Limits
In a notebook cell:
```python
import os
print(f"Granted CPU: {os.getenv('GRANTED_CPU')}")
print(f"Granted RAM: {os.getenv('GRANTED_MEMORY_GB')} GiB")

# Verify container limits
!cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us
!cat /sys/fs/cgroup/memory/memory.limit_in_bytes
```

---

## 🎯 What You've Built

✅ **Multi-user JupyterLab** with isolated containers  
✅ **Compute selection** - users choose CPU/RAM at spawn  
✅ **Persistent storage** - per-user Docker volumes  
✅ **S3-compatible storage** - MinIO for artifacts  
✅ **HTTPS access** - via Traefik with self-signed certs  
✅ **Resource enforcement** - Docker CPU/memory limits  

---

## 🐛 Common Issues

### Issue: "Port already in use"
```bash
# Check what's using port 443
sudo netstat -tlnp | grep 443

# Stop conflicting service
sudo systemctl stop apache2  # or nginx
```

### Issue: "Permission denied" on Docker
```bash
# Add user to docker group
sudo usermod -aG docker $USER
# Log out and back in
```

### Issue: Container won't spawn
```bash
# Check Hub logs
docker logs jupyterhub

# Check Docker socket permissions
ls -la /var/run/docker.sock

# Verify notebook image exists
docker images | grep minicolab
```

### Issue: Can't access MinIO from notebook
```bash
# Verify network
docker network inspect minicolab-net

# Check environment variables in notebook
!env | grep MINIO
```

---

## 🔄 Restart / Reset

### Restart services
```bash
docker compose restart
```

### Full reset (⚠️ deletes all data)
```bash
docker compose down -v
rm -rf data/
./scripts/setup-host.sh
# Then rebuild and restart (steps 3-4)
```

---

## 📚 Next Steps

Now that your prototype works:

1. **Add GPU support** - Build GPU image, test with PyTorch
2. **Implement quotas** - Set up XFS project quotas
3. **Add monitoring** - Deploy Prometheus + Grafana
4. **Build share service** - FastAPI for notebook sharing
5. **Deploy to domain** - Use real TLS with Let's Encrypt

See `PROJECT_DETAILS.md` for the full roadmap!

---

## 🆘 Need Help?

Check logs:
```bash
./scripts/logs.sh all
```

Check status:
```bash
./scripts/status.sh
```

Access admin panel:
```
https://localhost/hub/admin
```

---

**Congratulations! Your Mini-Colab prototype is running! 🎊**
