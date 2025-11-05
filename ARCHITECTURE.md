# Mini-Colab Architecture — Quick Prototype

*Technical architecture documentation for the prototype deployment*

---

## System Overview

```
                                    ┌─────────────────┐
                                    │   User Browser  │
                                    └────────┬────────┘
                                             │ HTTPS
                                             ▼
                                    ┌─────────────────┐
                                    │     Traefik     │
                                    │  (Reverse Proxy)│
                                    │  Self-signed TLS│
                                    └────────┬────────┘
                                             │
                    ┌────────────────────────┼──────────────────────┐
                    │                        │                      │
                    ▼                        ▼                      ▼
           ┌─────────────────┐     ┌──────────────┐      ┌─────────────────┐
           │   JupyterHub    │────▶│    MinIO     │      │  User Container │
           │  (DockerSpawner)│     │ (S3 Storage) │      │  (JupyterLab)   │
           └─────────┬───────┘     └──────────────┘      └─────────────────┘
                     │                                              ▲
                     └──────────────────────────────────────────────┘
                            Spawns & manages via Docker API
```

---

## Component Breakdown

### 1. Traefik (Reverse Proxy)

**Purpose:** TLS termination and routing

**Configuration:**
- Listens on port `443` (HTTPS)
- Routes to JupyterHub on port `8000`
- Uses self-signed certificates from `./certs/`
- Dashboard on `http://localhost:8080`

**Why Traefik:**
- Docker-native (discovers services via labels)
- Easy TLS with Let's Encrypt (production)
- Lightweight & fast

### 2. JupyterHub (Orchestrator)

**Purpose:** Multi-user notebook server orchestration

**Key Components:**
- **Spawner:** `DockerSpawner` - creates per-user containers
- **Authenticator:** `NativeAuthenticator` - username/password
- **Database:** SQLite at `/srv/jupyterhub/jupyterhub.sqlite`
- **Config:** `jupyterhub_config.py`

**Compute Selection Flow:**
1. User logs in → sees options form (CPU/RAM/storage)
2. Form submitted → `options_from_form()` parses selections
3. `pre_spawn_hook()` applies Docker limits
4. Container spawns with enforced resources

**Resource Enforcement:**
```python
# In jupyterhub_config.py pre_spawn_hook
spawner.extra_host_config = {
    'nano_cpus': cpu_cores * 1_000_000_000,  # e.g., 2 cores = 2B nano CPUs
    'mem_limit': f'{mem_gb}g',                # e.g., '8g'
    'memswap_limit': f'{mem_gb}g',            # Disable swap
    'pids_limit': 1024                        # Process limit
}
```

### 3. MinIO (Object Storage)

**Purpose:** S3-compatible artifact storage

**Buckets:**
- `user-artifacts` - per-user uploaded files
- `shared` - shared notebooks (future)
- `datasets` - common datasets (read-only)
- `backups` - automated backups (future)

**Access:**
- API: `http://minio:9000` (internal Docker network)
- Console: `http://localhost:9001` (external)
- Credentials: `minioadmin` / `minioadmin123` (⚠️ change in production)

### 4. User Containers (JupyterLab)

**Image:** `minicolab/datascience:latest`

**Base:** `jupyter/scipy-notebook:python-3.11`

**Installed Packages:**
- **Data Science:** numpy, pandas, matplotlib, seaborn, scikit-learn
- **ML Libraries:** xgboost, lightgbm, scikit-image
- **Storage:** boto3, s3fs (for MinIO access)
- **Viz:** plotly
- **Database:** sqlalchemy, psycopg2
- **JupyterLab Extensions:** jupyterlab-git, jupyterlab-lsp

**Storage:**
- Home directory: Docker named volume `home-<username>`
- Mounted at: `/home/jovyan` (persistent across restarts)

**Environment Variables:**
```bash
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123
GRANTED_CPU=2           # User's selected CPU
GRANTED_MEMORY_GB=8     # User's selected RAM
HOME_QUOTA_GB=10        # Advisory storage quota
```

**Security:**
- Runs as non-root user `jovyan` (uid 1000)
- CPU/memory limits enforced by Docker
- No host mounts (except user volume)
- No privileged mode

---

## Data Flow

### User Spawns Notebook

```
1. User → JupyterHub login
2. Hub → Presents options_form (CPU/RAM/storage)
3. User → Submits form
4. Hub → pre_spawn_hook applies Docker limits
5. Hub → Spawns container via Docker API
6. Container → Mounts volume home-<username>
7. Container → Starts JupyterLab server
8. Hub → Proxies user to container
9. User → Accesses JupyterLab
```

### User Uploads to MinIO

```
1. User → Notebook cell with boto3
2. boto3 → S3 API call to minio:9000
3. MinIO → Stores object in bucket
4. MinIO → Returns success
5. User → Can download via Console or API
```

---

## Storage Layout

```
PROJECT_ROOT/
├── data/
│   ├── hub-db/
│   │   └── jupyterhub.sqlite        # Hub database
│   ├── minio-data/
│   │   ├── user-artifacts/          # User uploads
│   │   │   ├── alice/
│   │   │   └── bob/
│   │   ├── shared/                  # Shared notebooks
│   │   ├── datasets/                # Common datasets
│   │   └── backups/                 # Backup snapshots
│   └── user-homes/                  # (future: XFS with quotas)
│
└── Docker Volumes:
    ├── home-alice                   # Alice's persistent home
    ├── home-bob                     # Bob's persistent home
    └── home-admin                   # Admin's persistent home
```

---

## Network Architecture

**Docker Network:** `minicolab-net` (bridge mode)

**Internal Communication:**
- Hub ↔ User containers: via Docker network (hub hostname resolves)
- User containers ↔ MinIO: via Docker network (`minio:9000`)
- Traefik ↔ Hub: via Docker network (`jupyterhub:8000`)

**External Access:**
- Browser → Traefik: `https://localhost:443`
- Browser → MinIO Console: `http://localhost:9001`
- Admin → Traefik Dashboard: `http://localhost:8080`

**Security:**
- User containers have no inbound ports exposed
- Only Hub and MinIO can communicate with user containers
- Traefik handles all external traffic

---

## Scalability & Limits

### Current Prototype Limits

| Resource | Limit | Notes |
|----------|-------|-------|
| **Concurrent Users** | ~10-15 | Depends on host CPU/RAM |
| **CPU per User** | 1-4 cores | Configurable in spawn form |
| **RAM per User** | 4-16 GiB | Configurable in spawn form |
| **Storage per User** | 10-50 GiB | Advisory (not enforced yet) |
| **Total Storage** | Host disk size | MinIO + volumes |

### Host Requirements (for 10-15 users)

- **CPU:** 16+ threads (allows 2 cores × 10 users + overhead)
- **RAM:** 128 GiB (allows 8 GiB × 10 users + 48 GiB for system/cache)
- **Disk:** 1 TB NVMe (user homes + MinIO)
- **GPU:** Optional (1-2 GPUs for shared access)

### Scale-Out Path

When you need >20 users or multiple machines:

1. **Migrate to k3s** (Kubernetes)
2. **Replace DockerSpawner** with KubeSpawner
3. **Add Longhorn** for distributed storage
4. **Deploy GPU Operator** for GPU scheduling
5. **Use Postgres** instead of SQLite

See `CURSOR_DETAILS.md` Section 3 for migration steps.

---

## Security Model

### Authentication & Authorization

- **Auth Method:** NativeAuthenticator (username/password)
- **Admin Users:** `admin` (set in config)
- **User Isolation:** Separate Docker containers per user
- **No shared kernels:** Each user has isolated Python runtime

### Container Security

✅ **Implemented:**
- Non-root user (jovyan, uid 1000)
- CPU/memory limits (via Docker)
- PID limit (1024 processes)
- No privileged mode
- No Docker socket mount

⚠️ **Not Yet Implemented (Production TODO):**
- Seccomp profile
- AppArmor profile
- Capability dropping
- Egress network filtering
- Image vulnerability scanning

### Network Security

- HTTPS only (self-signed in prototype)
- No user container ports exposed externally
- MinIO credentials passed via env vars (⚠️ use secrets in production)

---

## Monitoring & Observability

### Current (Prototype)

- **Logs:** `docker compose logs`
- **Status:** `docker ps`, custom `./scripts/status.sh`
- **Metrics:** None (manual inspection)

### Planned (Beta/Production)

- **Prometheus:** Scrape Hub, cAdvisor, Node Exporter
- **Grafana:** Dashboards for spawn times, resource usage, active users
- **Loki:** Log aggregation
- **Alertmanager:** Alerts for OOMs, disk full, failed spawns

---

## Development Workflow

### Local Development (this setup)

```bash
# Edit config
vim hub/jupyterhub_config.py

# Rebuild Hub
docker compose build hub
docker compose restart hub

# View logs
docker compose logs -f hub
```

### Remote Development (SSH + Cursor)

```bash
# On Windows/WSL, connect via SSH
ssh ubuntu@<host-ip>
cd mini-colab

# Use Cursor Remote SSH extension
# Edit files locally, run commands remotely
```

---

## Backup Strategy

### Current (Manual)

```bash
# Backup Hub database
cp data/hub-db/jupyterhub.sqlite data/hub-db/jupyterhub.sqlite.bak

# Backup MinIO buckets
docker exec minio mc mirror /data /backup
```

### Planned (Automated)

- Nightly cron job to snapshot:
  - Hub SQLite → tarball
  - MinIO buckets → compressed backup bucket
  - User volumes → rsync or borgbackup
- Retain 14 days of backups
- Off-host copy to remote S3 or NAS

---

## Performance Tuning

### Spawn Time Optimization

**Current:** ~30-60 seconds (image pull + container start)

**Improvements:**
1. Pre-pull images on host: `docker pull minicolab/datascience:latest`
2. Use image cache: Keep base layers hot
3. Reduce image size: Multi-stage builds, minimize layers
4. Fast storage: NVMe for Docker volumes

### Resource Allocation

**CPU Overcommit:** Safe to allocate 1.5× physical cores (users don't max out simultaneously)

**RAM Overcommit:** Not recommended (leads to OOMs and kills)

**Storage:** Use XFS project quotas (planned) to enforce per-user limits

---

## Troubleshooting

### Container Won't Spawn

1. Check Hub logs: `docker logs jupyterhub`
2. Verify image exists: `docker images | grep minicolab`
3. Check Docker API: `docker info`
4. Inspect failed spawn: `docker ps -a | grep jupyter`

### User Can't Access MinIO

1. Check network: `docker network inspect minicolab-net`
2. Verify MinIO running: `docker ps | grep minio`
3. Test from container: `docker exec jupyter-<user> curl -I http://minio:9000`
4. Check env vars: In notebook: `!env | grep MINIO`

### High CPU/RAM Usage

1. List running containers: `docker stats`
2. Identify heavy users: Sort by CPU/memory
3. Stop idle servers: Via Hub admin panel
4. Adjust limits: Edit `jupyterhub_config.py` defaults

---

## Future Enhancements

### Phase 2 (Beta)

- **GPU Profile:** Add GPU image with PyTorch/TensorFlow
- **Keycloak SSO:** Replace NativeAuthenticator
- **Postgres:** Migrate from SQLite for HA
- **XFS Quotas:** Enforce storage limits

### Phase 3 (Production)

- **Share Service:** FastAPI for notebook sharing
- **Team Workspaces:** Shared volumes per group
- **Monitoring Stack:** Prometheus + Grafana + Loki
- **Automated Backups:** Nightly snapshots

### Phase 4 (Scale-Out)

- **k3s Cluster:** Multi-node Kubernetes
- **KubeSpawner:** Replace DockerSpawner
- **Longhorn Storage:** Distributed PVs
- **GPU Operator:** NVIDIA GPU scheduling

---

**Document Version:** 0.1  
**Last Updated:** October 2025  
**Status:** Quick Prototype Architecture
