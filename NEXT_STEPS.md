# 🚀 Next Steps — Your Action Plan

**You're here:** Prototype code complete ✅  
**Next:** Deploy and test on your Ubuntu host

---

## 🎯 Immediate Actions (Next 30 Minutes)

### 1. Connect to Your Ubuntu Host

From your Windows machine with WSL:

```bash
# SSH to your Ubuntu host
ssh your-username@your-ubuntu-host-ip

# Navigate to where you want the project
cd ~
```

### 2. Get the Code

If you're creating this as a new repo:

```bash
# Initialize git repo with all the files I created
git init mini-colab
cd mini-colab

# Copy all the files we created from your PROJECT_Cloud directory
# Or manually create them following the structure
```

Or if you're using the current directory:

```bash
# We're already in d:\Hariohm\AU\CSE540\PROJECT_Cloud
# All files are ready to go!
```

### 3. Run the Setup

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Run initial setup (creates dirs, certs, .env)
./scripts/setup-host.sh
```

**Expected output:**
- ✅ Data directories created
- ✅ Self-signed certs generated
- ✅ `.env` file created with crypto key
- ✅ Docker verified
- ✅ (Optional) GPU detected

### 4. Build Images

```bash
# Option A: Use Makefile (recommended)
make build

# Option B: Manual commands
docker compose build hub
docker build -t minicolab/datascience:latest images/base-cpu/
```

**Expected time:** 5-10 minutes (first build)

### 5. Start Services

```bash
# Start everything
make start

# Or manually:
docker compose up -d

# Check status
make status
```

**Expected services running:**
- `jupyterhub`
- `traefik`
- `minio`

### 6. Access and Test

1. **Open browser:** https://localhost
2. **Accept self-signed cert warning**
3. **Sign up:** Create user `admin` with password `test123`
4. **Select resources:** 2 cores, 8 GiB RAM, 10 GiB storage
5. **Click Start** → wait 30-60 seconds
6. **JupyterLab opens!** 🎉

### 7. Run Welcome Notebook

1. In JupyterLab, open `welcome.ipynb`
2. Click **Run → Run All Cells**
3. Verify:
   - ✅ Resources shown correctly
   - ✅ Libraries import
   - ✅ Visualization renders
   - ✅ MinIO upload succeeds

### 8. Check MinIO

1. Open: http://localhost:9001
2. Login: `minioadmin` / `minioadmin123`
3. Navigate to `user-artifacts` bucket
4. See your uploaded `admin/test.txt` file

---

## ✅ Success Checklist

After completing steps 1-8:

- [ ] All services running (`docker ps` shows 3+ containers)
- [ ] Can access https://localhost without connection errors
- [ ] Can create users and login
- [ ] User can spawn notebook successfully
- [ ] Welcome notebook runs without errors
- [ ] MinIO accessible and shows uploaded file
- [ ] No critical errors in logs (`make logs`)

**If all checked:** 🎊 **Your prototype is working!**

---

## 🐛 Troubleshooting

### Port conflicts

```bash
# Check what's using the ports
sudo netstat -tlnp | grep -E '443|8000|9000|9001'

# Stop conflicting services
sudo systemctl stop apache2
sudo systemctl stop nginx
```

### Docker permission denied

```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Log out and back in for changes to take effect
exit
# SSH back in
```

### Container won't spawn

```bash
# Check Hub logs
docker logs jupyterhub

# Verify image exists
docker images | grep minicolab

# Check Docker daemon
systemctl status docker
```

### Can't access MinIO from notebook

```bash
# Check network
docker network inspect minicolab-net

# Verify MinIO running
docker ps | grep minio

# Test from Hub container
docker exec jupyterhub curl -I http://minio:9000
```

### Full reset

```bash
make reset
# Then start over from step 3
```

---

## 📋 Day 2-3 Tasks (After Prototype Works)

### Test with Multiple Users

1. Create 3-5 test users
2. Have each spawn a notebook
3. Monitor resources: `docker stats`
4. Test concurrent usage
5. Verify isolation (users can't see each other's files)

### Monitor Resource Usage

```bash
# Check CPU/RAM per container
docker stats

# Check disk usage
df -h
du -sh data/*

# Check volumes
docker volume ls | grep home-
```

### Create Sample Datasets

```bash
# Access MinIO container
docker exec -it minio sh

# Use mc (MinIO Client) to upload datasets
mc alias set local http://localhost:9000 minioadmin minioadmin123
mc cp /path/to/dataset.csv local/datasets/
```

### Document Common Tasks

Create an admin playbook:
1. How to add users
2. How to restart services
3. How to view logs
4. How to backup data
5. How to increase user quotas

---

## 🎯 Week 2 Goals

### Priority: GPU Support

**Goal:** Add GPU-enabled notebook image and profile

**Tasks:**
1. Create `images/base-gpu/Dockerfile`
2. Base on NVIDIA CUDA image
3. Install PyTorch or TensorFlow
4. Update spawn form with GPU option
5. Test GPU allocation with nvidia-smi

**Files to create:**
- `images/base-gpu/Dockerfile`
- Update `hub/jupyterhub_config.py` (add GPU profile)

### Priority: Storage Quotas

**Goal:** Enforce per-user storage limits

**Tasks:**
1. Create XFS partition for `/srv/userhomes`
2. Enable project quotas
3. Write provisioning script for users
4. Update DockerSpawner volumes to use host dirs
5. Test quota enforcement

**Files to create:**
- `scripts/setup-xfs-quotas.sh`
- `scripts/set-user-quota.sh`
- Update `hub/jupyterhub_config.py` (volume mapping)

### Priority: Monitoring (Basic)

**Goal:** Add basic resource monitoring

**Tasks:**
1. Deploy cAdvisor for container metrics
2. Create Grafana dashboard (optional)
3. Add disk space alerts
4. Monitor spawn times

**Files to create:**
- `monitoring/docker-compose.yml` (cAdvisor, Prometheus)
- `monitoring/grafana/dashboards/` (JSON definitions)

---

## 📈 Metrics to Track

### Week 1 (Prototype)

- [ ] Number of successful spawns
- [ ] Average spawn time
- [ ] Number of concurrent users tested
- [ ] Disk usage growth
- [ ] Any errors or crashes

### Week 2 (Enhancements)

- [ ] GPU utilization
- [ ] Storage quota violations
- [ ] Peak concurrent users
- [ ] Resource saturation points

---

## 🎓 Learn as You Go

### Understand the Stack

1. **Read JupyterHub docs:** [jupyterhub.readthedocs.io](https://jupyterhub.readthedocs.io/)
2. **Experiment with config:** Try changing CPU/RAM limits
3. **Explore MinIO:** Upload/download via web and API
4. **Watch Docker:** Use `docker logs`, `docker inspect`

### Customize for Your Use Case

1. **Add packages:** Edit `images/base-cpu/Dockerfile`
2. **Change limits:** Edit spawn form in `jupyterhub_config.py`
3. **Brand it:** Customize HTML templates (future)
4. **Add datasets:** Upload to MinIO `datasets` bucket

---

## 🚧 Common Pain Points & Solutions

### Spawn times too slow

- Pre-pull images on host: `docker pull minicolab/datascience:latest`
- Use faster disk (NVMe)
- Reduce image size (multi-stage builds)

### Running out of disk space

- Set up log rotation
- Clean old volumes: `docker volume prune`
- Implement storage quotas (Week 2)
- Move MinIO to larger partition

### Users want more RAM

- Increase host RAM
- Add more CPU cores
- Implement user tiers (admin vs student)
- Consider scale-out to k3s

### Want real domain name

- Get domain (e.g., lab.youruniversity.edu)
- Point DNS A record to host IP
- Replace Traefik config with Let's Encrypt
- Update `.env` with real domain

---

## 🎁 Quick Wins (Easy Enhancements)

### Add More Images

```bash
# Copy base-cpu to base-r
cp -r images/base-cpu images/base-r
# Edit Dockerfile to use R base image
# Add to spawn form options
```

### Customize Welcome Notebook

```bash
# Edit images/base-cpu/welcome.ipynb
# Add your institution's info
# Add links to your datasets
# Rebuild: make build-nb
```

### Add Admin Scripts

```bash
# Create scripts/backup-now.sh
# Create scripts/add-user.sh
# Create scripts/check-quotas.sh
```

### Brand the Login Page

```bash
# Add custom logo
# Edit Hub templates (future task)
# See JupyterHub template docs
```

---

## 📞 When You Need Help

### Check These First

1. **Logs:** `make logs-hub`
2. **Status:** `make status`
3. **Processes:** `docker ps -a`
4. **Networks:** `docker network ls`
5. **Volumes:** `docker volume ls`

### Search These Resources

- [JupyterHub Discourse](https://discourse.jupyter.org/c/jupyterhub/)
- [DockerSpawner Issues](https://github.com/jupyterhub/dockerspawner/issues)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/jupyterhub)

### Debug Systematically

1. Isolate the problem (Hub? Spawner? Container? Network?)
2. Check logs for that component
3. Try to reproduce with minimal config
4. Search error message
5. Ask on Discourse with full logs

---

## 🎉 Celebrate Milestones

- ✅ **Milestone 1:** Prototype deployed and working
- ⬜ **Milestone 2:** 5 users tested successfully
- ⬜ **Milestone 3:** GPU image added
- ⬜ **Milestone 4:** Storage quotas enforced
- ⬜ **Milestone 5:** Monitoring deployed
- ⬜ **Milestone 6:** Share service built
- ⬜ **Milestone 7:** Production-ready with real domain

---

## 🗺️ Roadmap at a Glance

```
Week 1  [████████████████████] Prototype ✅
Week 2  [░░░░░░░░░░░░░░░░░░░░] GPU + Quotas
Week 3  [░░░░░░░░░░░░░░░░░░░░] Monitoring + Share
Week 4  [░░░░░░░░░░░░░░░░░░░░] Keycloak + Postgres
Week 5+ [░░░░░░░░░░░░░░░░░░░░] Scale-out (k3s)
```

---

## ✅ You're Ready!

Everything you need is in place:

📂 **Code:** Complete and documented  
📖 **Docs:** QUICKSTART.md for deployment  
🛠️ **Tools:** Scripts and Makefile  
🚀 **Plan:** Clear next steps  

**Go deploy it!** 🎊

---

*Questions? Check PROJECT_STATUS.md for overview*  
*Problems? See QUICKSTART.md troubleshooting*  
*Deep dive? Read ARCHITECTURE.md*

**Good luck! You've got this! 💪**
