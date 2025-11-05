# 🚀 Docker Management Guide for Mini-Colab

## 📋 Overview

This guide covers the complete lifecycle management of your Mini-Colab JupyterHub deployment, including startup, shutdown, maintenance, and troubleshooting procedures.

## 🏗️ System Architecture

### **Services:**
- **JupyterHub** - Multi-user Jupyter server (Port 8000)
- **MinIO** - S3-compatible object storage (Ports 9000/9001)
- **Traefik** - Reverse proxy and SSL termination (Port 443)
- **User Containers** - Individual Jupyter environments (Port 8888)

### **Data Persistence:**
- **JupyterHub Database**: `./data/hub-db/` (SQLite + config)
- **User Volumes**: Docker named volumes `home-{username}`
- **MinIO Data**: `./data/minio-data/` (buckets and datasets)

---

## 🛑 Shutdown Procedures

### **1. Graceful Shutdown (Recommended)**

```bash
# Navigate to project directory
cd /home/hariohm/AU/Cloud/Project_Continue/PROJECT_Cloud

# Stop all services gracefully
docker compose down

# Verify all containers are stopped
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

**Expected Output:**
```
NAMES      STATUS   PORTS
(No containers should be running)
```

### **2. Force Shutdown (If Graceful Fails)**

```bash
# Stop with timeout
docker compose down --timeout 30

# Force stop all containers
docker compose down --volumes --remove-orphans

# Kill any remaining containers
docker kill $(docker ps -q) 2>/dev/null || true
```

### **3. Emergency Shutdown**

```bash
# Nuclear option - stop everything Docker-related
docker system prune -f
docker volume prune -f
docker network prune -f
```

⚠️ **Warning**: Emergency shutdown removes unused containers, volumes, and networks. Your user data in named volumes will be preserved, but temporary containers may be lost.

### **4. Selective Shutdown**

```bash
# Stop only specific services
docker compose stop jupyterhub minio

# Stop user containers only
docker stop $(docker ps -q --filter "name=jupyter-")

# Stop with data preservation
docker compose down --volumes=false
```

---

## 🚀 Startup Procedures

### **1. Normal Startup**

```bash
# Navigate to project directory
cd /home/hariohm/AU/Cloud/Project_Continue/PROJECT_Cloud

# Start all services
docker compose up -d

# Verify services are running
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

**Expected Output:**
```
NAMES           STATUS         PORTS
jupyterhub      Up 2 minutes   8000/tcp
minio           Up 2 minutes   0.0.0.0:9000-9001->9000-9001/tcp
traefik         Up 2 minutes   0.0.0.0:443->443/tcp
```

### **2. Startup with Logs Monitoring**

```bash
# Start services and monitor logs
docker compose up -d
docker compose logs -f --tail=50
```

### **3. Selective Startup**

```bash
# Start only core services
docker compose up -d minio traefik

# Start JupyterHub after MinIO is ready
docker compose up -d hub

# Start with custom user image
docker compose --profile build up -d user-notebook
```

### **4. Startup with Resource Verification**

```bash
# Start services
docker compose up -d

# Wait for services to be ready
sleep 10

# Verify all services are healthy
docker ps --filter "status=running" --format "table {{.Names}}\t{{.Status}}"

# Check MinIO connectivity
curl -s http://localhost:9000/minio/health/live

# Check JupyterHub API
curl -s http://localhost:8000/hub/api/info
```

---

## 🔍 Health Checks & Monitoring

### **1. Service Health**

```bash
# Check all container status
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Check container health (if health checks are configured)
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Health}}"

# Check resource usage
docker stats --no-stream
```

### **2. Application Health**

```bash
# JupyterHub API health
curl -s http://localhost:8000/hub/api/info | jq '.version'

# MinIO health
curl -s http://localhost:9000/minio/health/live

# MinIO web interface
curl -s http://localhost:9001 | head -5
```

### **3. User Container Monitoring**

```bash
# List active user containers
docker ps --filter "name=jupyter-" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Check specific user container resources
docker stats jupyter-demo --no-stream

# Inspect user container configuration
docker inspect jupyter-demo | jq '.HostConfig.Memory'
```

### **4. Log Monitoring**

```bash
# View recent logs for all services
docker compose logs --tail=20

# Monitor logs in real-time
docker compose logs -f

# Check specific service logs
docker logs jupyterhub --tail=50
docker logs minio --tail=50
docker logs traefik --tail=50

# Check user container logs
docker logs jupyter-demo --tail=20
```

---

## 🔧 Maintenance Procedures

### **1. Update Services**

```bash
# Pull latest images
docker compose pull

# Rebuild custom images
docker compose build --no-cache

# Restart with updates
docker compose up -d
```

### **2. Clean Up Resources**

```bash
# Remove stopped containers
docker container prune -f

# Remove unused images
docker image prune -f

# Remove unused volumes (CAUTION: check what's unused)
docker volume ls
docker volume prune -f

# Remove unused networks
docker network prune -f

# Full system cleanup (keeps user volumes)
docker system prune -f
```

### **3. Backup Procedures**

```bash
# Backup JupyterHub database and config
tar -czf backup-hub-$(date +%Y%m%d).tar.gz ./data/hub-db/

# Backup MinIO data
tar -czf backup-minio-$(date +%Y%m%d).tar.gz ./data/minio-data/

# Backup Docker volumes (user data)
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  -v $(pwd)/backups:/backup \
  loomchild/volume-backup backup home-demo > backups/home-demo-$(date +%Y%m%d).tar.gz
```

### **4. Restore Procedures**

```bash
# Restore JupyterHub data
tar -xzf backup-hub-20241201.tar.gz -C ./

# Restore MinIO data
tar -xzf backup-minio-20241201.tar.gz -C ./

# Restore user volumes
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  -v $(pwd)/backups:/backup \
  loomchild/volume-backup restore home-demo < backups/home-demo-20241201.tar.gz
```

---

## 🐛 Troubleshooting Guide

### **Common Startup Issues**

#### **1. Port Already in Use**
```bash
# Check what's using the ports
netstat -tlnp | grep -E ':(8000|9000|9001|443)'

# Stop conflicting services or change ports in docker-compose.yml
sudo systemctl stop apache2  # Example
```

#### **2. Network Issues**
```bash
# Check Docker networks
docker network ls

# Inspect network configuration
docker network inspect minicolab-net

# Recreate network if corrupted
docker compose down
docker network rm minicolab-net 2>/dev/null || true
docker compose up -d
```

#### **3. Image Build Failures**
```bash
# Clean build cache
docker system prune -f
docker builder prune -f

# Rebuild specific image
docker compose build --no-cache user-notebook

# Check build logs
docker compose build user-notebook
```

### **Runtime Issues**

#### **1. User Container Won't Start**
```bash
# Check JupyterHub logs
docker logs jupyterhub --tail=50

# Check for old containers with stale network references
docker rm $(docker ps -aq --filter "name=jupyter-")

# Restart JupyterHub
docker compose restart hub
```

#### **2. MinIO Connection Issues**
```bash
# Check MinIO logs
docker logs minio --tail=20

# Verify MinIO is accessible
curl http://localhost:9000/minio/health/live

# Reset MinIO client configuration
docker exec user-notebook mc alias remove myminio 2>/dev/null || true
docker exec user-notebook mc alias set myminio http://minio:9000 minioadmin minioadmin123
```

#### **3. Resource Limits Not Applied**
```bash
# Check Docker resource limits
docker inspect jupyter-demo --format='CPU: {{.HostConfig.CpuQuota}}/{{.HostConfig.CpuPeriod}}, Memory: {{.HostConfig.Memory}}'

# Verify cgroups are accessible
docker exec jupyter-demo cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max
```

#### **4. Data Persistence Issues**
```bash
# Check volume exists
docker volume ls | grep home-demo

# Inspect volume
docker run --rm -v home-demo:/data alpine ls -la /data

# Check volume mount in container
docker inspect jupyter-demo | jq '.[0].Mounts[] | select(.Name | contains("home-"))'
```

### **Performance Issues**

#### **1. High Memory Usage**
```bash
# Monitor memory usage
docker stats --no-stream

# Check for memory leaks in user containers
docker exec jupyter-demo ps aux --sort=-%mem | head -10

# Restart problematic containers
docker compose restart
```

#### **2. Slow Container Startup**
```bash
# Check system resources
free -h
df -h

# Optimize Docker daemon
echo '{"experimental": true, "storage-driver": "overlay2", "max-concurrent-downloads": 10}' | sudo tee /etc/docker/daemon.json
sudo systemctl restart docker
```

---

## 📊 Monitoring & Analytics

### **1. Resource Usage Tracking**

```bash
# Real-time monitoring
docker stats

# Historical resource usage (requires additional setup)
# Can integrate with Prometheus + Grafana for advanced monitoring
```

### **2. User Activity Monitoring**

```bash
# Active user containers
docker ps --filter "name=jupyter-" --format "table {{.Names}}\t{{.RunningFor}}\t{{.Status}}"

# JupyterHub user activity (requires API access)
curl -s http://localhost:8000/hub/api/users | jq '.[] | select(.server != null) | .name'
```

### **3. Storage Usage**

```bash
# Docker volume sizes
docker system df -v

# Individual volume inspection
docker run --rm -v home-demo:/data alpine du -sh /data

# MinIO bucket sizes
docker exec user-notebook mc du myminio/
```

---

## 🔒 Security Considerations

### **1. Access Control**
- Change default passwords in production
- Use proper authentication (LDAP, OAuth)
- Implement HTTPS certificates
- Restrict network access with firewalls

### **2. Data Protection**
- Regular backups of persistent volumes
- Encrypt sensitive data
- Monitor access logs
- Implement proper user isolation

### **3. Container Security**
- Keep images updated
- Run containers as non-root users
- Use resource limits to prevent DoS
- Regularly scan for vulnerabilities

---

## 📋 Quick Reference Commands

### **Daily Operations:**
```bash
# Start services
docker compose up -d

# Check status
docker ps

# View logs
docker compose logs -f --tail=20

# Stop services
docker compose down
```

### **Maintenance:**
```bash
# Update and restart
docker compose pull && docker compose up -d

# Clean up
docker system prune -f

# Backup
tar -czf backup-$(date +%Y%m%d).tar.gz ./data/
```

### **Troubleshooting:**
```bash
# Check service health
docker ps --filter "status=running"

# Inspect failing container
docker inspect <container_name>

# Check resource usage
docker stats --no-stream

# View detailed logs
docker logs <container_name> --tail=100
```

---

## 🚨 Emergency Procedures

### **1. Complete System Reset**
```bash
# Stop everything
docker compose down --volumes --remove-orphans

# Remove all containers and networks
docker system prune -f
docker volume prune -f
docker network prune -f

# Clean restart
docker compose up -d
```

### **2. Data Recovery**
```bash
# If volumes are accidentally deleted
# Restore from backup
tar -xzf backup-20241201.tar.gz -C ./

# Recreate user volumes from backup
# (Requires volume backup tool)
```

### **3. Service Recovery**
```bash
# If a service crashes
docker compose restart <service_name>

# If multiple services fail
docker compose down && docker compose up -d

# Check for Docker daemon issues
sudo systemctl status docker
sudo systemctl restart docker
```

---

## 📚 Additional Resources

### **Documentation Links:**
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [JupyterHub Documentation](https://jupyterhub.readthedocs.io/)
- [MinIO Documentation](https://docs.min.io/)
- [Traefik Documentation](https://doc.traefik.io/)

### **Useful Tools:**
- **Portainer**: Web UI for Docker management
- **ctop**: Top-like interface for containers
- **docker-slim**: Container optimization
- **Watchtower**: Automatic container updates

### **Monitoring Solutions:**
- **Prometheus + Grafana**: Advanced monitoring
- **ELK Stack**: Log aggregation and analysis
- **cAdvisor**: Container metrics collection

---

## 🎯 Best Practices

### **1. Regular Maintenance**
- Weekly service restarts
- Monthly image updates
- Daily log reviews
- Weekly backups

### **2. Monitoring**
- Set up alerts for service failures
- Monitor resource usage trends
- Track user activity patterns
- Log analysis for security events

### **3. Backup Strategy**
- Daily incremental backups
- Weekly full system backups
- Test restore procedures monthly
- Off-site backup storage

### **4. Security**
- Regular security updates
- Access log monitoring
- User activity auditing
- Network security hardening

---

**Remember**: Always test procedures in a development environment before applying to production systems! 🔒

This comprehensive guide ensures you can reliably manage your Mini-Colab deployment with confidence. 📚
