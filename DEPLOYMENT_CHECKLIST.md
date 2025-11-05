# 📋 Mini-Colab Deployment Checklist

Use this checklist to deploy the quick prototype from scratch.

---

## Pre-Deployment

### Host Requirements

- [ ] Ubuntu 20.04 LTS or later
- [ ] Docker 24.0+ installed
- [ ] Docker Compose v2.0+ installed
- [ ] 16+ CPU threads
- [ ] 64+ GiB RAM (128 GiB recommended)
- [ ] 500+ GiB disk space (1+ TB recommended)
- [ ] (Optional) NVIDIA GPU + nvidia-container-toolkit

### Network Requirements

- [ ] Ports 443, 8000, 9000, 9001 available
- [ ] Firewall allows inbound on 443 (HTTPS)
- [ ] (Optional) Domain name configured (or use localhost)

### Access Requirements

- [ ] SSH access to host (if remote)
- [ ] User in `docker` group
- [ ] Sudo privileges for initial setup

---

## Deployment Steps

### 1. Clone Repository

```bash
cd ~
git clone <repo-url> mini-colab
cd mini-colab
```

- [ ] Repository cloned
- [ ] Working directory is `mini-colab/`

### 2. Run Initial Setup

```bash
chmod +x scripts/*.sh
./scripts/setup-host.sh
```

**This script does:**
- Creates data directories
- Generates self-signed TLS certificates
- Creates `.env` with random crypto key
- Checks Docker and GPU setup

- [ ] Setup script completed successfully
- [ ] `data/`, `certs/` directories exist
- [ ] `.env` file created with unique `JUPYTERHUB_CRYPT_KEY`
- [ ] Self-signed certificates in `certs/cert.crt` and `certs/cert.key`

### 3. Build Images

```bash
# Build JupyterHub
docker compose build hub

# Build notebook image
docker build -t minicolab/datascience:latest images/base-cpu/
```

- [ ] Hub image built (tag: `jupyterhub`)
- [ ] Notebook image built (tag: `minicolab/datascience:latest`)
- [ ] Verify: `docker images | grep -E "jupyterhub|minicolab"`

**Expected build time:** 5-10 minutes (depends on internet speed)

### 4. Start Services

```bash
docker compose up -d
```

- [ ] All services started (`jupyterhub`, `traefik`, `minio`, `minio-init`)
- [ ] Verify: `docker compose ps` shows all running
- [ ] MinIO buckets initialized (check logs: `docker logs minio-init`)

**Wait 30 seconds for services to stabilize**

### 5. Verify Access

```bash
# Check status
./scripts/status.sh

# Check logs
docker compose logs
```

- [ ] JupyterHub accessible at https://localhost (accept cert warning)
- [ ] MinIO Console accessible at http://localhost:9001
- [ ] Traefik Dashboard at http://localhost:8080
- [ ] No errors in logs

---

## Post-Deployment Configuration

### 6. Create Admin User

**Option A: Self-Signup (Recommended)**

1. Go to https://localhost/hub/signup
2. Create username `admin`, password `test123`
3. Login and access admin panel at https://localhost/hub/admin
4. (No authorization needed for first user)

**Option B: Via Config**

Already configured in `jupyterhub_config.py`:
```python
c.Authenticator.admin_users = {'admin'}
```

- [ ] Admin user created
- [ ] Admin can access https://localhost/hub/admin

### 7. Create Test Users

**Via Signup Page:**

Visit https://localhost/hub/signup and create:

| Username | Password | Notes |
|----------|----------|-------|
| alice | test123 | Test student |
| bob | test123 | Test student |
| instructor | test123 | Test instructor |

**Via Admin Panel:**

1. Login as `admin`
2. Go to https://localhost/hub/admin
3. Click "Add Users"
4. Enter usernames (one per line)
5. Click "Add Users"
6. Authorize users in the list

- [ ] At least 2 test users created
- [ ] Users authorized (if using NativeAuthenticator)

### 8. Test First Spawn

1. Login as `alice`
2. Select resources:
   - CPU: 2 cores
   - RAM: 8 GiB
   - Storage: 10 GiB
3. Click "Start"
4. Wait for spawn (~30-60 seconds)
5. JupyterLab opens

- [ ] User can spawn successfully
- [ ] JupyterLab interface loads
- [ ] File browser visible

### 9. Test Welcome Notebook

In JupyterLab:

1. Open `welcome.ipynb`
2. Run all cells (Kernel → Restart & Run All)
3. Verify outputs:
   - Resource allocation displayed
   - Libraries import (numpy, pandas, etc.)
   - Iris visualization renders
   - MinIO upload succeeds

- [ ] Welcome notebook runs without errors
- [ ] All cells execute successfully
- [ ] Visualization displays
- [ ] MinIO test passes

### 10. Verify MinIO Storage

1. Open http://localhost:9001
2. Login: `minioadmin` / `minioadmin123`
3. Navigate to `user-artifacts` bucket
4. Find `alice/test.txt` uploaded from notebook

- [ ] MinIO Console accessible
- [ ] Can login with default credentials
- [ ] Buckets visible: `user-artifacts`, `shared`, `datasets`, `backups`
- [ ] Test file from notebook visible

### 11. Test Multiple Users

1. Spawn notebook for `alice` (if not already)
2. In another browser/incognito: login as `bob`
3. Spawn notebook for `bob`
4. Verify both running: `docker ps | grep jupyter-`

- [ ] Multiple users can spawn simultaneously
- [ ] Each has isolated container
- [ ] No conflicts or errors

### 12. Test Resource Limits

In a notebook cell:

```python
import os
import psutil

print(f"Granted CPU: {os.getenv('GRANTED_CPU')}")
print(f"Granted RAM: {os.getenv('GRANTED_MEMORY_GB')} GiB")
print(f"System RAM: {psutil.virtual_memory().total / (1024**3):.1f} GiB")

# Try to allocate memory up to limit
import numpy as np
gb = int(os.getenv('GRANTED_MEMORY_GB', 8))
try:
    arr = np.zeros((gb * 1024 * 1024 * 128,), dtype=np.int8)  # ~gb GiB
    print(f"✅ Allocated {gb} GiB")
except MemoryError:
    print(f"❌ MemoryError (limit enforced)")
```

- [ ] Environment variables set correctly
- [ ] Memory allocation respects container limit
- [ ] CPU limits apply (check with stress test)

---

## Security Checklist (Prototype)

- [ ] Self-signed certs working (HTTPS enforced)
- [ ] Users run as non-root in containers
- [ ] Admin panel accessible only to admin users
- [ ] MinIO not exposed on public network
- [ ] Default passwords documented (⚠️ change in production)

**⚠️ Production TODO:**
- [ ] Change MinIO credentials in `.env`
- [ ] Use real TLS certificates (Let's Encrypt)
- [ ] Disable `open_signup` in Hub config
- [ ] Enable egress filtering
- [ ] Add image vulnerability scanning

---

## Monitoring Checklist

- [ ] Can view logs: `docker compose logs -f`
- [ ] Status script works: `./scripts/status.sh`
- [ ] Can see user containers: `docker ps`
- [ ] Disk usage monitored: `df -h`
- [ ] Container stats: `docker stats`

**Production TODO:**
- [ ] Deploy Prometheus + Grafana
- [ ] Set up Loki for log aggregation
- [ ] Configure Alertmanager
- [ ] Create dashboards

---

## Backup Checklist (Manual)

Initial backup procedure:

```bash
# Backup Hub database
cp data/hub-db/jupyterhub.sqlite data/hub-db/jupyterhub.sqlite.$(date +%Y%m%d)

# Backup MinIO data
tar czf minio-backup-$(date +%Y%m%d).tar.gz data/minio-data/

# List user volumes
docker volume ls | grep home-
```

- [ ] Hub database backed up
- [ ] MinIO data backed up
- [ ] Backup stored off-host (external drive / remote S3)

**Production TODO:**
- [ ] Automate nightly backups (cron)
- [ ] Test restore procedure
- [ ] Retain 14 days of backups

---

## Documentation Checklist

- [ ] README.md read and understood
- [ ] QUICKSTART.md followed successfully
- [ ] ARCHITECTURE.md reviewed
- [ ] Admin knows how to add users
- [ ] Admin knows how to view logs
- [ ] Admin knows how to restart services

---

## Acceptance Criteria

Before marking deployment complete:

- [ ] ✅ All services running without errors
- [ ] ✅ At least 3 users can spawn notebooks
- [ ] ✅ Resource selection working (CPU/RAM/storage)
- [ ] ✅ MinIO accessible and working
- [ ] ✅ Welcome notebook runs successfully
- [ ] ✅ Multiple users can work simultaneously
- [ ] ✅ User data persists across container restarts
- [ ] ✅ Logs accessible and readable
- [ ] ✅ Admin panel functional
- [ ] ✅ Backup procedure documented

---

## Troubleshooting Quick Reference

### Service won't start
```bash
docker compose logs <service-name>
docker compose restart <service-name>
```

### User can't spawn
```bash
docker logs jupyterhub
docker images | grep minicolab  # Verify image exists
```

### Port conflicts
```bash
sudo netstat -tlnp | grep -E '443|8000|9000'
sudo systemctl stop apache2  # or conflicting service
```

### Reset everything
```bash
make reset  # or:
docker compose down -v
rm -rf data/
./scripts/setup-host.sh
make build
make start
```

---

## Next Steps After Deployment

1. **Add GPU Support**
   - Build GPU image with PyTorch/TensorFlow
   - Test GPU allocation

2. **Implement Storage Quotas**
   - Set up XFS partition with project quotas
   - Migrate from named volumes

3. **Add Monitoring**
   - Deploy Prometheus + Grafana stack
   - Create dashboards

4. **Build Share Service**
   - FastAPI for notebook sharing
   - MinIO presigned URLs

5. **Plan Production Deployment**
   - Real domain with Let's Encrypt
   - Keycloak SSO
   - Postgres migration

---

## Sign-Off

**Deployed by:** _________________  
**Date:** _________________  
**Host:** _________________  
**Status:** ☐ Success  ☐ Issues (see notes below)  

**Notes:**

---

**Deployment Version:** 0.1 (Quick Prototype)  
**Document Last Updated:** October 2025
