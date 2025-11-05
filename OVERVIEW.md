# 🎨 Mini-Colab Visual Overview

*A visual guide to understanding your new platform*

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER'S BROWSER                          │
│                     https://localhost                           │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTPS (TLS)
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TRAEFIK REVERSE PROXY                        │
│                  (Self-signed certificates)                     │
│                      Port 443 → 8000                            │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                       JUPYTERHUB                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  NativeAuthenticator (username/password)                 │  │
│  │  SQLite Database (/srv/jupyterhub/jupyterhub.sqlite)     │  │
│  │  DockerSpawner (creates user containers)                 │  │
│  └──────────────────────────────────────────────────────────┘  │
└───────┬────────────────────┬────────────────────────────┬───────┘
        │                    │                            │
        │ Spawn              │ Stats/Logs                 │ S3 API
        ▼                    ▼                            ▼
┌──────────────┐    ┌──────────────┐           ┌──────────────────┐
│ User: alice  │    │ User: bob    │           │      MINIO       │
│──────────────│    │──────────────│           │    (S3 Storage)  │
│ JupyterLab   │    │ JupyterLab   │           │                  │
│ Python 3.11  │    │ Python 3.11  │           │ Buckets:         │
│              │    │              │           │  • user-artifacts│
│ CPU: 2 cores │    │ CPU: 4 cores │           │  • shared        │
│ RAM: 8 GiB   │    │ RAM: 16 GiB  │           │  • datasets      │
│              │    │              │           │  • backups       │
│ Volume:      │    │ Volume:      │           │                  │
│ home-alice   │    │ home-bob     │           │ Console: :9001   │
└──────────────┘    └──────────────┘           └──────────────────┘
```

---

## 🔄 User Spawn Flow

```
┌──────┐
│ User │
└───┬──┘
    │ 1. Opens https://localhost
    ▼
┌─────────────┐
│   Traefik   │
└─────┬───────┘
      │ 2. Routes to Hub
      ▼
┌──────────────┐
│ JupyterHub   │
│ Login Page   │
└──────┬───────┘
       │ 3. User enters credentials
       ▼
┌──────────────────┐
│ Authentication   │
│ NativeAuth OK    │
└──────┬───────────┘
       │ 4. Hub shows spawn form
       ▼
┌─────────────────────────────────────────┐
│       RESOURCE SELECTION FORM           │
│                                         │
│  Image:    [CPU - Data Science ▼]      │
│                                         │
│  CPU:      [1] [2] [4] cores            │
│  Memory:   [4] [8] [16] GiB             │
│  Storage:  [10] [20] [50] GiB           │
│                                         │
│              [Start Server]             │
└─────────────────┬───────────────────────┘
                  │ 5. User submits
                  ▼
        ┌──────────────────┐
        │ pre_spawn_hook() │
        │  Apply limits:   │
        │  • nano_cpus     │
        │  • mem_limit     │
        │  • volume        │
        └────────┬─────────┘
                 │ 6. Spawn container
                 ▼
        ┌─────────────────────┐
        │ Docker API Call     │
        │ docker run ...      │
        │  --cpus=2           │
        │  --memory=8g        │
        │  --volume=home-user │
        └────────┬────────────┘
                 │ 7. Container starts
                 ▼
        ┌──────────────────────┐
        │   User Container     │
        │   JupyterLab Server  │
        │   :8888 (internal)   │
        └────────┬─────────────┘
                 │ 8. Hub proxies traffic
                 ▼
        ┌──────────────────────┐
        │   User's JupyterLab  │
        │   Interface Loads    │
        │   welcome.ipynb      │
        └──────────────────────┘
```

---

## 💾 Storage Layout

```
HOST FILESYSTEM
│
├─ /srv/jupyterhub/                    (Docker volume: hub data)
│  └─ jupyterhub.sqlite                (User accounts, sessions)
│
├─ Docker Volumes/                     (Per-user persistent homes)
│  ├─ home-alice/
│  │  ├─ welcome.ipynb
│  │  ├─ my_analysis.ipynb
│  │  └─ data/
│  │     └─ dataset.csv
│  │
│  ├─ home-bob/
│  │  ├─ welcome.ipynb
│  │  └─ project/
│  │     └─ notebook.ipynb
│  │
│  └─ home-admin/
│     └─ ...
│
└─ /data/minio-data/                   (MinIO object storage)
   ├─ user-artifacts/
   │  ├─ alice/
   │  │  ├─ test.txt
   │  │  └─ results.csv
   │  │
   │  └─ bob/
   │     └─ model.pkl
   │
   ├─ shared/                          (Shared notebooks - future)
   ├─ datasets/                        (Common datasets)
   └─ backups/                         (Automated backups)
```

---

## 🎛️ Resource Enforcement

### How Docker Limits Work

```python
# In jupyterhub_config.py, pre_spawn_hook()

User selects: 2 cores, 8 GiB RAM
                ↓
spawner.extra_host_config = {
    'nano_cpus': 2 * 1_000_000_000,    # 2 billion nano CPUs
    'mem_limit': '8g',                  # 8 GiB RAM
    'memswap_limit': '8g',              # Disable swap
    'pids_limit': 1024                  # Max 1024 processes
}
                ↓
Docker enforces via cgroups:
  /sys/fs/cgroup/cpu/...
  /sys/fs/cgroup/memory/...
                ↓
User container CANNOT exceed limits
(Kernel OOM killer if exceeded)
```

### Visual Limit Example

```
Host: 16 cores, 128 GiB RAM
├─ JupyterHub:      1 core,   2 GiB  [Used: 0.5 core, 1 GiB]
├─ Traefik:         0.5 core, 512 MiB [Used: 0.1 core, 200 MiB]
├─ MinIO:           1 core,   2 GiB  [Used: 0.3 core, 800 MiB]
├─ User alice:      2 cores,  8 GiB  [Used: 1.2 cores, 5 GiB] ← ENFORCED
├─ User bob:        4 cores, 16 GiB  [Used: 2.8 cores, 12 GiB] ← ENFORCED
├─ User charlie:    2 cores,  8 GiB  [Used: 0.5 cores, 2 GiB] ← ENFORCED
└─ System overhead: 6.5 cores, 95.5 GiB available

Total allocated: 9.5/16 cores, 32.5/128 GiB
System can still handle more users!
```

---

## 🔒 Security Model

```
LAYERS OF ISOLATION

┌─────────────────────────────────────────────────────────┐
│ NETWORK ISOLATION                                       │
│  • Users cannot access other user containers            │
│  • No external ports exposed on user containers         │
│  • Docker bridge network (minicolab-net)                │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│ PROCESS ISOLATION                                       │
│  • Each user = separate Docker container                │
│  • Separate PID namespace                               │
│  • Separate network namespace                           │
│  • Cannot see other users' processes                    │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│ FILESYSTEM ISOLATION                                    │
│  • User A home: home-alice volume                       │
│  • User B home: home-bob volume                         │
│  • No shared mounts (except MinIO via S3 API)           │
│  • Read-only root filesystem (optional, future)         │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│ RESOURCE LIMITS                                         │
│  • CPU: Hard cgroup limit (nano_cpus)                   │
│  • RAM: OOM killer if exceeded                          │
│  • PIDs: Max 1024 processes                             │
│  • Disk: Advisory quota (enforce with XFS later)        │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│ USER PRIVILEGES                                         │
│  • Non-root user: jovyan (uid 1000)                     │
│  • No sudo inside container                             │
│  • No privileged mode                                   │
│  • No Docker socket mount                               │
└─────────────────────────────────────────────────────────┘
```

---

## 📊 Data Flow Examples

### Example 1: User Uploads Data to MinIO

```
┌──────────────────────────────────────────────────────┐
│ User's Notebook Cell:                                │
│                                                       │
│ import boto3                                          │
│ s3 = boto3.client('s3', endpoint_url='http://...') │
│ s3.upload_file('data.csv', 'user-artifacts', '...')  │
└────────────────────┬─────────────────────────────────┘
                     │ HTTP POST
                     ▼
┌──────────────────────────────────────────────────────┐
│ MinIO Container                                      │
│  Receives file at http://minio:9000                  │
│  Stores in /data/user-artifacts/alice/data.csv       │
└────────────────────┬─────────────────────────────────┘
                     │ Persists to
                     ▼
┌──────────────────────────────────────────────────────┐
│ Host Filesystem                                      │
│  /path/to/PROJECT_Cloud/data/minio-data/             │
│    user-artifacts/alice/data.csv                     │
└──────────────────────────────────────────────────────┘
```

### Example 2: User Saves Notebook

```
┌──────────────────────────────────────────────────────┐
│ JupyterLab UI: File → Save                           │
│  User edits my_notebook.ipynb                        │
└────────────────────┬─────────────────────────────────┘
                     │ Writes to
                     ▼
┌──────────────────────────────────────────────────────┐
│ Container Filesystem                                 │
│  /home/jovyan/my_notebook.ipynb                      │
│  (Mounted from Docker volume)                        │
└────────────────────┬─────────────────────────────────┘
                     │ Persists to
                     ▼
┌──────────────────────────────────────────────────────┐
│ Docker Volume: home-alice                            │
│  /var/lib/docker/volumes/home-alice/_data/           │
│    my_notebook.ipynb                                 │
│                                                       │
│  ✅ SURVIVES container restart!                      │
└──────────────────────────────────────────────────────┘
```

---

## 🎯 Component Responsibilities

```
┌─────────────────────────────────────────────────────┐
│ TRAEFIK                                             │
│ ✓ TLS termination (HTTPS)                          │
│ ✓ Routing (localhost → jupyterhub:8000)            │
│ ✓ Certificate management                           │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ JUPYTERHUB                                          │
│ ✓ User authentication                              │
│ ✓ Spawn user containers (via DockerSpawner)       │
│ ✓ Proxy traffic to user containers                │
│ ✓ Resource allocation (compute selection)         │
│ ✓ Idle culling (2 hours)                          │
│ ✓ Admin panel                                      │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ USER CONTAINERS                                     │
│ ✓ Run JupyterLab server                           │
│ ✓ Execute user's code                             │
│ ✓ Access MinIO via boto3                          │
│ ✓ Persist notebooks to volume                     │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ MINIO                                               │
│ ✓ S3-compatible object storage                    │
│ ✓ Multi-bucket organization                       │
│ ✓ Web console                                      │
│ ✓ Artifact persistence                            │
└─────────────────────────────────────────────────────┘
```

---

## 🔄 State Transitions

### Container Lifecycle

```
     ┌─────────┐
     │  NULL   │  (User not logged in)
     └────┬────┘
          │ User logs in
          ▼
     ┌─────────┐
     │ PENDING │  (Spawning...)
     └────┬────┘
          │ Docker creates container
          ▼
     ┌─────────┐
     │ RUNNING │  (JupyterLab active)
     └────┬────┘
          │ User stops or idle timeout
          ▼
     ┌─────────┐
     │ STOPPED │  (Container removed)
     └────┬────┘
          │ User re-spawns
          ▼
     ┌─────────┐
     │ RUNNING │  (Data persists via volume!)
     └─────────┘
```

---

## 📈 Scaling Path

### Current: Single Node (Prototype)

```
┌────────────────────────────────────┐
│      Ubuntu Host (One PC)          │
│  ┌──────────────────────────────┐  │
│  │  JupyterHub + DockerSpawner  │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  User containers (Docker)    │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  MinIO (single instance)     │  │
│  └──────────────────────────────┘  │
│                                    │
│  Capacity: ~10-15 concurrent users │
└────────────────────────────────────┘
```

### Future: k3s Cluster (Scale-Out)

```
┌────────────────────────────────────────────────────────┐
│                    k3s Cluster                         │
│                                                        │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │  Node 1      │  │  Node 2      │  │  Node 3     │ │
│  │  (Hub)       │  │  (Workers)   │  │  (GPU)      │ │
│  │              │  │              │  │             │ │
│  │ JupyterHub   │  │ User Pods    │  │ GPU Pods    │ │
│  │ Postgres     │  │ User Pods    │  │             │ │
│  │ Prometheus   │  │              │  │             │ │
│  └──────────────┘  └──────────────┘  └─────────────┘ │
│                                                        │
│  ┌──────────────────────────────────────────────┐     │
│  │  Longhorn (Distributed Storage)              │     │
│  └──────────────────────────────────────────────┘     │
│                                                        │
│  Capacity: 50+ concurrent users                       │
└────────────────────────────────────────────────────────┘
```

---

## 🛠️ File Roles

### Critical Files

| File | Role | Edit Frequency |
|------|------|----------------|
| `jupyterhub_config.py` | Hub configuration | Often |
| `docker-compose.yml` | Service orchestration | Rarely |
| `images/base-cpu/Dockerfile` | Notebook environment | Medium |
| `.env` | Secrets & config | Rarely |

### Documentation Files

| File | Purpose | Audience |
|------|---------|----------|
| `README.md` | Project overview | Everyone |
| `QUICKSTART.md` | Deployment guide | Admins |
| `ARCHITECTURE.md` | Technical details | Developers |
| `PROJECT_STATUS.md` | Current state | Everyone |
| `NEXT_STEPS.md` | Action plan | You! |

---

## 🎨 Color Coding (for diagrams)

```
🟦 Infrastructure  (Traefik, Docker, k3s)
🟩 JupyterHub      (Hub, Spawner, Auth)
🟨 User Workloads  (Containers, Notebooks)
🟧 Storage         (MinIO, Volumes)
🟥 Security        (TLS, Auth, Limits)
```

---

## 📚 Quick Reference Card

```
┌──────────────────────────────────────────────────────┐
│          MINI-COLAB QUICK REFERENCE                  │
├──────────────────────────────────────────────────────┤
│ Access Points:                                       │
│  • JupyterHub:    https://localhost                  │
│  • MinIO Console: http://localhost:9001              │
│  • Traefik Dash:  http://localhost:8080              │
├──────────────────────────────────────────────────────┤
│ Default Credentials:                                 │
│  • MinIO: minioadmin / minioadmin123                 │
│  • Hub:   (create via signup page)                   │
├──────────────────────────────────────────────────────┤
│ Common Commands:                                     │
│  • Start:   make start                               │
│  • Stop:    make stop                                │
│  • Logs:    make logs-hub                            │
│  • Status:  make status                              │
│  • Rebuild: make build                               │
├──────────────────────────────────────────────────────┤
│ Directories:                                         │
│  • Config:   hub/jupyterhub_config.py                │
│  • Images:   images/base-cpu/                        │
│  • Data:     data/ (hub-db, minio-data)              │
│  • Scripts:  scripts/                                │
├──────────────────────────────────────────────────────┤
│ Resource Limits (default):                           │
│  • CPU:      1-4 cores                               │
│  • RAM:      4-16 GiB                                │
│  • Storage:  10-50 GiB (advisory)                    │
└──────────────────────────────────────────────────────┘
```

---

**This overview provides visual context for understanding your Mini-Colab platform!**

Refer back to this when:
- Explaining the system to others
- Debugging issues (follow the flow)
- Planning enhancements (understand dependencies)
- Scaling decisions (capacity planning)

