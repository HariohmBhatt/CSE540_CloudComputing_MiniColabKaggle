# Mini‑Colab — Complete Plan (Sharing, Scale‑Out, Remote Dev)

*Last updated: 05 Oct 2025*

This document extends the MVP plan to add:

* **Notebook sharing & collaboration** (read‑only links, fork/clone, team workspaces; optional RTC later)
* **On‑demand compute selection** (CPU cores, RAM, storage quota per session/user)
* **Plug‑in new compute nodes** (grow to a small cluster cleanly)
* **Remote development via SSH with Cursor**

All changes keep the stack open‑source, start small on one Ubuntu PC, and scale to k3s when you add nodes.

---

## 0) Quick Summary of What’s New

* **Sharing:**

  * Phase 1: Publish notebook to **MinIO /shared** with **read‑only signed link** + "Fork to My Home".
  * Phase 2: **Team workspaces**: per‑group **shared RW volume** or **S3 prefix**; role‑based access via Keycloak groups.
  * Phase 3 (optional): **JupyterLab Real‑Time Collaboration (RTC)** for synchronous editing on the same server/pod.

* **On‑Demand Compute:**

  * Users choose CPU cores, RAM, and storage at spawn time.
  * MVP (DockerSpawner): enforce via `nano_cpus`, `mem_limit`; storage via **XFS project quotas** on per‑user homes.
  * Scale‑out (KubeSpawner): enforce via **requests/limits** (CPU, memory), and PVC size per profile.

* **Add Nodes Any Time:**

  * Path to **k3s cluster** + **Zero‑to‑JupyterHub (Helm)**.
  * One‑page checklist to join a new node, label GPU/CPU, and let users schedule there.

* **Cursor Remote Dev:**

  * SSH into the Ubuntu host; edit files and run compose/helm commands from Cursor.

---

## 1) Notebook Sharing & Collaboration

### 1.1 Phase 1 — Share by Link (Read‑Only) + Fork

**Mechanics**

* Add a small **FastAPI** "Share Service" behind the portal:

  * Endpoint `POST /share` takes a path in a user’s home (e.g., `/home/jovyan/project.ipynb`).
  * Copies the notebook to **MinIO** under `s3://shared/<uid>/<slug>.ipynb`.
  * Stores metadata in **Hub DB** (or a small Postgres table): owner, source path, S3 key, created_at, expiry.
  * Returns a **pre‑signed GET URL** (e.g., 7 days) and a permanent short URL that redirects to a new pre‑signed link on access.
* In JupyterLab, add a **Launcher button** (simple nbextension/iframe to portal) "Share → Read‑only link".
* Add "**Fork to My Home**" action on the portal: downloads from S3 and saves into the current user’s home.

**Pros**

* Immediate; works with today’s MVP.
* No risk of overwriting owner’s copy; consumers fork.

**Notes**

* For large notebooks/data, prefer zips or a project folder → tar before upload.
* Put shares in separate MinIO bucket (e.g., `shared`) with read policy via **signed URLs only**.

### 1.2 Phase 2 — Team Workspaces (RW)

**Mechanics**

* **Keycloak** groups map to JupyterHub groups (e.g., `team-vision`), and to **Linux group IDs** inside containers.
* Provide a **shared volume** per team (Docker: bind mount a host directory; K8s: PVC per team), mounted at `/workspace/<team>` RW for group members.
* Ownership model: root‑owned dir with `setgid` bit + group write. Example on host for Docker:

  ```bash
  sudo groupadd team-vision
  sudo mkdir -p /srv/teamspaces/vision
  sudo chgrp team-vision /srv/teamspaces/vision
  sudo chmod 2775 /srv/teamspaces/vision
  # DockerSpawner volumes map this dir read-write for team members
  ```
* Add a portal UI to request new teams, manage membership (admin workflow via Keycloak).

**Alternative (S3)**

* Use prefixes `s3://teamspaces/<team>/` with the **S3 contents manager** in JupyterLab (e.g., `jupyterlab-s3-browser`).
* Pros: versioned, cheaper backups. Cons: not POSIX semantics; notebooks saved via S3 API.

### 1.3 Phase 3 — Real‑Time Collaboration (Optional)

* **JupyterLab RTC** can be enabled so two users edit the **same notebook** concurrently.
* Constraints:

  * Users must be on the **same server** (MVP) or in the same **K8s pod** or via a shared RTC document provider.
  * Start with team workspaces and async collaboration; enable RTC later if truly needed.

---

## 2) On‑Demand Compute Selection (CPU/RAM/Storage)

### 2.1 MVP (DockerSpawner) — Implementation

**UI** (options form rendered by Hub) — allow a small, bounded set of choices:

```python
# hub/jupyterhub_config.py (excerpt)
def options_form(spawner):
    return """
    <h3>Environment</h3>
    <select name="image">
      <option value="jupyter/datascience-notebook:python-3.10">CPU - Datascience</option>
      <option value="local/datasci:gpu">GPU - PyTorch</option>
    </select>
    <h3>Compute</h3>
    <label>CPU cores:</label>
    <select name="cpu">
      <option value="1">1</option>
      <option value="2" selected>2</option>
      <option value="4">4</option>
    </select>
    <label>Memory (GiB):</label>
    <select name="mem">
      <option value="4">4</option>
      <option value="8" selected>8</option>
      <option value="16">16</option>
    </select>
    <h3>Storage (Home quota, GiB)</h3>
    <select name="home_quota">
      <option value="10" selected>10</option>
      <option value="20">20</option>
      <option value="50">50</option>
    </select>
    """

def options_from_form(spawner, formdata):
    spawner.image = formdata.get('image', ['jupyter/datascience-notebook:python-3.10'])[0]
    spawner.user_options = {
        'cpu': int(formdata.get('cpu', ['2'])[0]),
        'mem': int(formdata.get('mem', ['8'])[0]),
        'home_quota': int(formdata.get('home_quota', ['10'])[0]),
    }

c.Spawner.options_form = options_form
c.Spawner.options_from_form = options_from_form

# Apply CPU/MEM limits and GPU pass-through
c.DockerSpawner.device_requests = []

def pre_spawn_hook(spawner):
    # CPU/MEM limits
    cpu = spawner.user_options.get('cpu', 2)
    mem_gb = spawner.user_options.get('mem', 8)
    spawner.extra_host_config.update({
        'nano_cpus': cpu * 1_000_000_000,        # 1 core = 1e9
        'mem_limit': f"{mem_gb}g",
        'pids_limit': 1024,
    })
    # GPU only for gpu images
    if 'gpu' in getattr(spawner, 'image', ''):
        spawner.extra_host_config.update({
            'device_requests': [{
                'Driver': 'nvidia', 'Count': 1, 'Capabilities': [['gpu']]
            }]
        })
    # Storage quota enforcement handled outside (XFS project quotas)

c.Spawner.pre_spawn_hook = pre_spawn_hook
```

**Storage Quotas (per‑user home via XFS project quotas)**

* Create an XFS filesystem mounted at `/srv/userhomes` with **project quotas** (e.g., separate NVMe partition).
* Map each Docker volume for user home to a subdir under `/srv/userhomes/<username>` using the **local** driver with `type=none,device=<dir>,o=bind`.
* Set per‑user project IDs and quotas via a provisioning script.

Provisioning example:

```bash
# One-time: ensure /srv/userhomes is XFS with prjquota. /etc/fstab example:
# UUID=...  /srv/userhomes  xfs  defaults,prjquota  0  2

sudo xfs_quota -x -c 'report -h' /srv/userhomes

# For a user 'alice' with 20 GiB quota
sudo mkdir -p /srv/userhomes/alice
# Assign a unique project ID (e.g., 10001) and path mapping
echo "10001:/srv/userhomes/alice" | sudo tee -a /etc/projid
sudo sed -i '/^#?10001:/d' /etc/projects 2>/dev/null || true
echo "10001:/srv/userhomes/alice" | sudo tee -a /etc/projects
sudo xfs_quota -x -c 'project -s 10001' /srv/userhomes
sudo xfs_quota -x -c 'limit -p bsoft=18g bhard=20g 10001' /srv/userhomes
```

DockerSpawner volume mapping (per user):

```python
# In jupyterhub_config.py, dynamically map user homes to their path
import os

def volume_map_for(user):
    u = user.name
    host_dir = f"/srv/userhomes/{u}"
    os.makedirs(host_dir, exist_ok=True)
    return {
        host_dir: {'bind': '/home/jovyan', 'mode': 'rw'}
    }

c.DockerSpawner.volumes = volume_map_for
```

> Alternative: keep Docker named volumes and enforce quotas via loopback XFS mounted per volume root (more plumbing). The host‑dir approach is simpler for quotas.

### 2.2 Scale‑Out (KubeSpawner)

* Present **profiles** via `profileList` with CPU/memory/GPU and **PVC size** per option.
* Enforce with requests/limits and PVC per user (or per server) using **StorageClass** (Longhorn) with size from profile.

`values.yaml` (z2jh excerpt):

```yaml
singleuser:
  image:
    name: jupyter/datascience-notebook
    tag: python-3.10
  storage:
    type: dynamic
    dynamic:
      storageClass: longhorn
      pvcNameTemplate: claim-{username}-{servername}
      storageAccessModes: ["ReadWriteOnce"]
      storage: 10Gi  # default, overridden by profiles
  profileList:
    - display_name: "CPU Small (1c/4Gi, 10Gi home)"
      description: "Quick edits"
      kubespawner_override:
        cpu_limit: 1
        mem_limit: 4G
        storage: 10Gi
    - display_name: "CPU Medium (2c/8Gi, 20Gi home)"
      kubespawner_override:
        cpu_limit: 2
        mem_limit: 8G
        storage: 20Gi
    - display_name: "GPU (1x, 2c/12Gi, 20Gi home)"
      kubespawner_override:
        cpu_limit: 2
        mem_limit: 12G
        extra_resource_limits:
          nvidia.com/gpu: 1
        storage: 20Gi
```

> Add **ResourceQuota/LimitRange** per namespace to cap total usage and prevent abuse.

---

## 3) Add Compute Nodes Any Time (Scale‑Out Plan)

### 3.1 When you’re ready to scale

* **Why:** You want to add a second box and schedule user pods across nodes.
* **What to change:** Move from DockerSpawner to **k3s + KubeSpawner** using the **Zero‑to‑JupyterHub** Helm chart.

### 3.2 Install k3s (server on the current box)

```bash
curl -sfL https://get.k3s.io | sudo sh -s - server \
  --disable traefik \
  --write-kubeconfig-mode 644
# Kubeconfig at /etc/rancher/k3s/k3s.yaml
kubectl get nodes
```

### 3.3 Join a new node

On each new node:

```bash
curl -sfL https://get.k3s.io | sudo K3S_URL=https://<server-ip>:6443 \
  K3S_TOKEN=$(sudo cat /var/lib/rancher/k3s/server/node-token) sh -
```

### 3.4 Storage & GPU

* Install **Longhorn** (UI makes it easy) for dynamic PVCs:

  ```bash
  kubectl apply -f https://raw.githubusercontent.com/longhorn/longhorn/master/deploy/longhorn.yaml
  ```
* For GPUs on GPU nodes:

  ```bash
  kubectl apply -f https://raw.githubusercontent.com/NVIDIA/gpu-operator/master/deployments/gpu-operator.yaml
  kubectl label node <gpu-node> nvidia.com/gpu.present=true
  ```

### 3.5 Deploy JupyterHub (Helm)

```bash
helm repo add jupyterhub https://jupyterhub.github.io/helm-chart/
helm repo update
helm upgrade --install hub jupyterhub/jupyterhub \
  --namespace hub --create-namespace \
  --values values.yaml
```

Use the `profileList` shown above for on‑demand compute; enable ingress (Traefik or NGINX) and TLS (cert‑manager or keep Caddy in front and reverse‑proxy to NodePort).

### 3.6 Node & workload placement

* Label nodes: `kubectl label node node-a role=hub`, `kubectl label node node-b role=workers`, `kubectl label node gpu-1 accelerator=nvidia`.
* In `values.yaml`, use `nodeSelector`/`affinity` to place Hub on `role=hub` and singleuser pods on worker/gpu nodes.

---

## 4) Sharing — Portal & API Details

### 4.1 Share Service (FastAPI)

**Endpoints**

* `POST /share` { `path`, `visibility` = `link|team|org`, `expires_in` }
* `GET /s/<slug>` → generates and redirects to a new **pre‑signed URL** (never exposes raw S3 key)
* `POST /fork` { `slug` } → copies object from S3 to current user home

**Data model** (Postgres table `shares`)

```
share_id (uuid pk)
owner_user
s3_key
visibility (link/team/org)
team_name (nullable)
created_at, expires_at
slug (short unique)
```

**MinIO policy**

* Bucket `shared` is **private**.
* Only the Share Service has RW keys; users access via **pre‑signed GET** links.

### 4.2 Team Workspaces (volume or S3)

* **Volume mode**: mount `/srv/teamspaces/<team>` into user containers of team members.
* **S3 mode**: mount via lab extension (s3 browser) with credentials scoped to prefix.

---

## 5) Security & Abuse Prevention (additions)

* **Share scanning**: run `nbconvert --clear-output` optionally on share; antivirus scan large uploads (ClamAV) if you open public submissions.
* **Rate limits** on Share Service endpoints; log IP/user for auditing.
* **Quota guards**: team workspaces have size caps (XFS quotas or S3 bucket quota / lifecycle rules).
* **Egress policy**: restrict user containers to package mirrors, docs, MinIO; block arbitrary internet for non‑admin roles (optional, via iptables/Calico in k8s).

---

## 6) Remote Development with Cursor (SSH)

### 6.1 Host prep

```bash
sudo apt update && sudo apt -y install openssh-server
sudo systemctl enable --now ssh
sudo ufw allow OpenSSH  # already done earlier
```

Create a dedicated user (e.g., `dev`) with docker access:

```bash
sudo adduser dev
sudo usermod -aG docker dev
# Add your SSH public key to /home/dev/.ssh/authorized_keys
```

If the machine is behind NAT, use **Tailscale** or **Cloudflare Tunnel** to expose SSH securely.

### 6.2 Connect from Cursor

* In Cursor, choose **SSH** → add host `dev@your.domain`.
* Pick the repo directory (`~/mini-colab`).
* Use the built‑in terminal to run `docker compose` and `helm` commands.
* Configure **Cursor Tasks/Prompts** to run scripts like `hub build`, `stack up`, `backup test`.

> Keep long‑running monitoring in tmux or a second terminal (Cursor supports multiple panes).

---

## 7) Updated Repo Layout

```
mini-colab/
├─ README.md (Cursor Kickoff)
├─ reverse-proxy/
├─ minio/
├─ hub/
│  ├─ Dockerfile
│  ├─ docker-compose.yml
│  └─ jupyterhub_config.py  # now with compute-selection form
├─ images/
├─ monitoring/
├─ backups/
├─ portal/               # NEW: minimal Next.js or FastAPI templates
│  ├─ share-service/     # FastAPI (S3 presign, fork)
│  └─ ui/                # (optional) Next.js for share pages
└─ teamspaces/           # if using volume-based team workspaces (host dirs)
```

---

## 8) Roadmap Addendum (with new features)

* **Week 1–2 (MVP hardening):**

  * Compute selection (CPU/RAM) in DockerSpawner; XFS quotas per user homes.
  * Share by link (read‑only), fork.
* **Week 3–4 (Beta):**

  * Team workspaces (volume mode), Keycloak groups mapping; basic Share portal.
  * Monitoring dashboards for quotas (disk usage per home/team).
* **Week 5–6 (Prod v1):**

  * Postgres for Hub; Share metadata; backup & restore of shares.
  * Security hardening on share endpoints; link expiry and revocation.
* **Week 7+ (Scale‑out):**

  * Migrate to k3s; Longhorn; profileList for CPU/RAM/GPU/PVC size.
  * Optional: RTC; S3‑based teamspaces; Keycloak SSO for portal.

**Success criteria additions**

* Users can generate a read‑only share link and another user can fork it into their home.
* Team members see `/workspace/<team>` mounted RW; non‑members cannot read.
* User can pick CPU/RAM/storage; limits are enforced; sessions are stable.
* New node can be joined and user pods schedule there within an hour following the checklist.

---

## 9) Operational Playbooks (new entries)

* **Create a team workspace (volume mode)**

  1. Create group in Keycloak `team-<name>`; add members.
  2. On host, create `/srv/teamspaces/<name>`; setgid + group perms.
  3. Update Hub volume mapping to mount this path RW when user ∈ group.
* **Revoke a share**: set `expires_at` to now; delete S3 object if needed; portal denies downloads immediately (since it issues fresh signed URLs).
* **Increase a user’s home quota**: update XFS project quota and restart the user server (not the hub).
* **Join a new compute node**: follow Section 3; verify Longhorn is healthy; label node; roll a test profile spawn.

---

## 10) Appendix — Minimal Share Service (pseudo‑spec)

* **Auth**: Bearer token passed from JupyterHub cookie/session to Share Service (service account verifies user via Hub API or Keycloak).
* **Presign**: Use MinIO SDK `presigned_get_object(bucket, key, expiry=… )`.
* **Fork**: Download object to `/home/jovyan/<basename>` for the requesting user; ensure safe path handling.

---

## 11) Appendix — Risks & Mitigations (new)

* **Quota evasion via temp dirs**: ensure notebooks run with HOME on the quota‑enforced path; mask `/tmp` growth via memory limits.
* **Hot‑spot datasets**: cache popular datasets on fast local NVMe; use RO bind mount or read‑through from MinIO.
* **Node heterogeneity**: label nodes (gpu/cpu/ram‑tiers); provide matching profiles; avoid surprises.
* **Share link leakage**: short TTL, revocation, and audit logs; never make buckets public.

---

## 12) One‑glance Checklists

### Add a Team Workspace (volume mode)

* [ ] Keycloak group created, members assigned
* [ ] Host dir `/srv/teamspaces/<team>` exists, `chmod 2775`, `chgrp team-<team>`
* [ ] Hub volume mapping mounts it RW for group members
* [ ] Test create/edit by two users; non‑member denial confirmed

### Add a Compute Node

* [ ] k3s agent joined, `kubectl get nodes` shows Ready
* [ ] Longhorn healthy; default StorageClass set
* [ ] GPU Operator installed on GPU node (if applicable)
* [ ] Profiles deploy to the new node (nodeSelector/affinity ok)

### Enable Compute Selection (DockerSpawner)

* [ ] options_form shows CPU/RAM/storage choices
* [ ] nano_cpus & mem_limit applied correctly (inspect container)
* [ ] XFS quota reflects chosen `home_quota`

---

This plan integrates sharing, user‑selectable compute, node expansion, and remote development while staying aligned with the MVP you’ve already begun. Replace the snippets in your current repo where indicated, and you can iterate toward Beta without re‑architecting.