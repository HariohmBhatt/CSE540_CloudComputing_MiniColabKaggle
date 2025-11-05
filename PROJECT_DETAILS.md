# Mini‑Colab Platform — Comprehensive Project Plan

*Last updated: 04 Oct 2025*

---

## 0) Executive Summary

We will build a lightweight, open‑source, Colab‑like platform that lets users run Jupyter notebooks in the browser on our own hardware. The MVP runs on a single high‑spec PC and scales to a small Kubernetes cluster. Core pillars: isolation (per‑user containers), persistence (per‑user storage + object store), fair‑use (quotas + culling), observability (metrics/logs), and a clean UX (portal + JupyterLab).

**Primary users:** students, TAs, researchers, instructors.

**Primary outcomes (12 weeks):** production‑ready MVP with 20 concurrent users, <60s median spawn time, nightly backups and documented recovery, SSO, GPU profiles.

---

## 1) Problem Statement & Goals

**Problem:** Affordable, managed compute for notebooks is limited (timeouts, fixed stacks, opaque limits). Self‑hosting is complex and insecure if done ad‑hoc.

**Goals:**

* Deliver a managed multi‑tenant Jupyter environment on limited hardware.
* Guarantee persistence, isolation, and predictable performance.
* Offer curated CPU/GPU stacks (Python/R; optional Julia) with easy upgrades.
* Provide operational excellence: monitoring, logging, backups, and documented runbooks.
* Enable growth to multi‑node cluster without re‑architecting.

**Non‑goals (Phase 1):** marketplace, graded assignments (nbgrader at Phase 2), auto‑scaling to cloud, billing.

---

## 2) Scope & Success Criteria

**In scope:** user portal, auth, JupyterHub orchestration, per‑user storage, object store, datasets area, quotas, idle culling, GPU enablement, observability, backups, admin docs.

**Success metrics (SLOs):**

* **Availability:** 99.5% monthly.
* **Latency:** median spawn < 60s; p95 < 90s.
* **Capacity:** 20 concurrent users on MVP node; OOM rate < 1% sessions.
* **Data safety:** nightly backups; monthly restore drill pass.
* **Security:** containers non‑root; basic egress allowlist; image scanning with zero High/Critical vulns in base images.

---

## 3) Personas & Top Tasks

* **Student:** launch notebook, access datasets, save work, install extra libs.
* **Instructor/TA:** publish course image, verify quotas, share datasets, monitor usage.
* **Admin/SRE:** provision users, rotate secrets, upgrade images, restore backups, monitor health.

Top tasks mapped to features are listed in the Feature Matrix (Section 6).

---

## 4) Requirements

### 4.1 Functional

* Account system with SSO (Keycloak OIDC) and roles (admin/instructor/student).
* Launch per‑user JupyterLab with selectable profiles (CPU, GPU, RAM/CPU caps).
* Persist user home; provide shared read‑only dataset mount; S3 object store for artifacts.
* Image catalog (Python, R; optional Julia) with version tags.
* Idle culling after configurable inactivity.
* Portal with usage indicators, docs, and links to datasets/artifacts.

### 4.2 Non‑Functional

* Security baseline (non‑root, seccomp/AppArmor, capabilities dropped, egress policy).
* Observability: Prometheus + Grafana dashboards; Loki logs; Alertmanager.
* Backups: MinIO + hub DB, retain 14 days; restore automation.
* Documentation: user guide; admin playbooks; on‑call runbook.

---

## 5) High‑Level Architecture

**MVP (single PC):** Ubuntu LTS → Caddy/Traefik (TLS) → JupyterHub + Configurable‑HTTP‑Proxy → DockerSpawner → per‑user container (JupyterLab). Storage: Docker volumes (per‑user) + `/datasets` (RO) + MinIO (S3) for artifacts. Monitoring: Prometheus/cAdvisor/Node Exporter + Grafana; logs via Loki.

**Scale‑out path:** k3s + Zero‑to‑JupyterHub (Helm) + KubeSpawner; Longhorn (PVs); NVIDIA GPU Operator; Traefik Ingress; Postgres for hub DB.

**Network posture:** HTTPS only; hub internal; user pods/containers no inbound; limited egress to package mirrors and MinIO.

---

## 6) Feature Matrix (Release Phases)

| Feature    | MVP (Wk 2–4)                 | Beta (Wk 5–8)      | Prod v1 (Wk 9–12)          |
| ---------- | ---------------------------- | ------------------ | -------------------------- |
| Auth       | Native/OAuth                 | Keycloak OIDC      | SSO with groups/roles      |
| User envs  | Python (CPU/GPU)             | + R                | + repo2docker images       |
| Storage    | Per‑user volume; datasets RO | MinIO artifacts    | Quotas + S3 lifecycle      |
| Quotas     | CPU/RAM; pids; GPU count     | Disk quota         | Per‑user concurrent caps   |
| Culling    | 60–120 min                   | Tuned per role     | Exceptions for instructors |
| Monitoring | Prometheus/Grafana           | Loki logs          | Alerting & runbooks        |
| DB         | SQLite                       | Postgres migration | Backups & PITR             |
| Security   | Non‑root, seccomp, caps drop | Egress allowlist   | Image signing & Trivy CI   |
| Docs       | Basic user/admin             | Troubleshooting    | Runbook & DR tests         |

---

## 7) Detailed Design

### 7.1 Images & Environments

* **Base CPU:** `ghcr.io/org/datasci:py310` (mamba, numpy/pandas/matplotlib/sklearn, jupyterlab, nb_conda_kernels).
* **Base GPU:** add CUDA/cuDNN, PyTorch and/or TensorFlow.
* **R image:** `ghcr.io/org/datasci:r-4.4-tidyverse`.
* **Image policy:** immutable tags; rebuild monthly; Trivy scan in CI; SBOM attached.

### 7.2 Resource Controls

* CPU quotas (nano_cpus), mem limits, pids_limit, read‑only root FS, `no-new-privileges`, cap drop ALL, masked `/proc` subsets.
* GPU via `device_requests` (Docker) or limits/requests (K8s). One GPU per session default.
* Idle culler service with whitelist labels for long jobs.

### 7.3 Storage Layout

* Per‑user volume: `home-{username}` → `/home/jovyan` (XFS/EXT4, project quotas optional).
* Shared datasets: bind‑mount RO at `/datasets`; curated index JSON.
* MinIO buckets: `artifacts/`, `checkpoints/`, `backups/` with lifecycle rules (e.g., purge old checkpoints after 30–60 days).

### 7.4 Security Controls

* Run as uid:gid `1000:1000`; drop NET_RAW, SYS_ADMIN, etc.
* Seccomp & AppArmor profiles; disallow privileged; disable Docker socket mount.
* Outbound allowlist: MinIO endpoint, PyPI/Conda mirrors, OS repos; rate‑limit egress.
* Secrets via env files (MVP) → Keycloak & Kubernetes Secrets (later). Rotate quarterly.

### 7.5 Observability

* **Dashboards:** node (CPU, MEM, disk IO), GPU utilization, active servers, spawn latency, OOMs, culler activity, MinIO health.
* **Alerts:** high memory (>90% for 10m), low disk (<15%), hub 5xx rate, failed spawns, MinIO offline, backup failure.

---

## 8) Implementation Plan (Work Packages)

### WP‑A Infrastructure (Wk 1–2)

* Provision Ubuntu LTS; enable UFW/Fail2ban; install Docker + nvidia‑container‑toolkit.
* Configure Caddy/Traefik with Let’s Encrypt for `platform.example.com`.
* Create `docker-compose` for: JupyterHub, Prometheus, Grafana, Loki, MinIO.

### WP‑B JupyterHub & Auth (Wk 2–3)

* Configure DockerSpawner with CPU/GPU profiles, volumes, security opts.
* Set up NativeAuthenticator (temp) and GitHub OAuth. Seed admin account(s).
* Add cull‑idle service; test with 2–3 test users.

### WP‑C Images & Datasets (Wk 3–4)

* Build base CPU/GPU images; push to GHCR; attach SBOM and Trivy reports.
* Mount `/datasets` RO; create dataset index and sample notebooks.

### WP‑D Storage & Backups (Wk 4–5)

* Deploy MinIO; create buckets; configure credentials.
* Script nightly backups (minio buckets + hub DB + user volumes snapshot). Document restore.

### WP‑E Observability & Runbooks (Wk 5–6)

* Grafana dashboards; Loki log aggregation; Alertmanager to email/Slack.
* Draft runbooks: user add/remove, restarting hub, rotating TLS, image rollouts, backup restore, upgrading CUDA/driver.

### WP‑F Security Hardening (Wk 6–7)

* Apply seccomp/AppArmor; enforce egress allowlist; add rate‑limits.
* Add Trivy scan gate in CI; document patch cadence.

### WP‑G Beta & Feedback (Wk 7–8)

* Onboard pilot course (10–15 users); gather metrics; tune quotas and culling.

### WP‑H Production v1 (Wk 9–12)

* Migrate hub to Postgres; integrate Keycloak SSO; finalize documentation.
* Load test to 20–30 concurrent sessions; fix bottlenecks.

---

## 9) Project Timeline (12 Weeks)

* **Week 1:** Host hardening, Docker, proxy, domain/TLS.
* **Week 2:** JupyterHub + DockerSpawner up; simple auth; first notebook works.
* **Week 3:** GPU profile; datasets mount; base images v1.
* **Week 4:** MinIO; artifacts flow; basic dashboards.
* **Week 5:** Backups; restore drill #1; logs via Loki.
* **Week 6:** Alerting; runbooks v1.
* **Week 7:** Security hardening; Trivy in CI.
* **Week 8:** Pilot beta; feedback.
* **Week 9:** Postgres migration; Keycloak SSO.
* **Week 10:** Documentation v1; load testing.
* **Week 11:** Performance tuning; recovery drill #2.
* **Week 12:** Production go‑live; post‑mortem template; handover.

---

## 10) Resource Plan & Bill of Materials

**Hardware (MVP):**

* 1× PC: 16–32 CPU threads, 64–128 GB RAM, 2 TB NVMe, 1× or 2× NVIDIA GPU (e.g., RTX 3080/4090) depending on budget.
* External backup disk or remote S3 bucket.

**Software:** Ubuntu LTS, Docker, Caddy/Traefik, JupyterHub, Prometheus/Grafana, Loki, MinIO, Keycloak (later), Postgres (later). All open‑source.

**Team (RACI):**

* **PM** (Responsible for roadmap, stakeholders)
* **Platform Engineer** (Infra/JupyterHub/images)
* **SRE** (Monitoring, backups, security)
* **TA/Instructor** (Images content, datasets)

---

## 11) Risk Register & Mitigations

* **GPU driver conflicts:** Pin versions; keep tested matrix; perform rollouts in maintenance windows.
* **Disk saturation:** Quotas, alerts at 80/90%; S3 lifecycle rules; archive old artifacts.
* **Abuse / crypto‑mining:** Egress allowlist, CPU/GPU quotas, culling, audit logs.
* **Data loss:** Nightly backups; monthly restore drills; off‑host copy.
* **Vendor lock‑in:** Open‑source stack; container images portable; k3s path documented.

---

## 12) Quality, Testing & Acceptance

* **Functional tests:** automated notebook smoke (nbclient) on each image.
* **Load tests:** concurrent spawn + kernel execution (locust + custom spawner scripts).
* **Security tests:** Trivy scans; container runtime checks; basic network pen‑test.
* **DR tests:** restore user home + MinIO buckets into staging; compare checksums.
* **Acceptance:** SLOs met; runbooks reviewed; pilot sign‑off by instructor.

---

## 13) Operational Playbooks (excerpts)

* **Add user:** create in Keycloak (role), ensure storage volume exists, share portal link.
* **Rotate TLS:** Caddy auto‑renews; keep fallback manual cert steps.
* **Upgrade image:** build → scan (Trivy) → tag → rollout canary to instructor group → full switch.
* **Restore from backup:** stop hub services → restore DB/volumes → verify → start → announce.
* **CUDA/driver upgrade:** drain users; snapshot volumes; install driver; reboot; validation notebooks.

---

## 14) API & Portal (optional in Phase 1)

* **FastAPI** service: expose usage metrics, datasets catalog, artifacts listing, and admin actions.
* **Portal (Next.js):** launch cards (CPU/GPU), recent notebooks, dataset browser, docs/FAQ, quota banner.

---

## 15) Migration to k3s (Phase 4)

Steps:

1. Install k3s on 2–3 nodes; containerd default. 2) Deploy Longhorn; validate PVs. 3) Helm install Zero‑to‑JupyterHub (values.yaml for spawner, auth, storage). 4) Install NVIDIA GPU Operator on GPU node(s). 5) Migrate hub DB → Postgres Helm. 6) Move MinIO to HA (erasure coding) or keep single‑node + replicas. 7) Cut traffic via Traefik Ingress. 8) Run canary group; expand.

---

## 16) Documentation Plan

* **User Guide:** sign‑in, select profile, working with datasets, saving to MinIO, troubleshooting.
* **Instructor Guide:** building images, pinning dependencies, publishing datasets, grading tips (future nbgrader).
* **Admin Guide:** install/upgrade, quotas, backups, monitoring, migration.

---

## 17) Future Enhancements

* Team/shared workspaces (group PVCs/S3 prefixes); nbgrader; job queue for long‑running batch tasks; autoscaling to cloud; billing/credits; notebook sharing links with signed URLs; model registry integration.

---

## 18) Acceptance Checklist (Go‑Live)

* [ ] SSO on; roles assigned; admin break‑glass account documented
* [ ] p95 spawn < 90s with 20 users
* [ ] Nightly backups pass + restore drill in last 30 days
* [ ] Dashboards and alerts configured with on‑call target
* [ ] Security baseline enforced; Trivy clean (High/Critical = 0)
* [ ] User & admin documentation published

---

## 19) Appendices

* **A. Baseline `jupyterhub_config.py` snippets** (Spawner, culler, security opts)
* **B. `docker-compose.yml` outline** (Hub, Caddy, MinIO, Prometheus, Grafana, Loki)
* **C. Values.yaml skeleton** for Zero‑to‑JupyterHub (Phase 4)
* **D. Metrics dictionary** (names, units, alert thresholds)
d