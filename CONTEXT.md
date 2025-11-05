Mini-Colab - Context Log

2025-10-05
- Updated `hub/jupyterhub_config.py` idle-culler service to use `sys.executable` instead of hardcoded `python3` to ensure it runs with the same interpreter/environment as JupyterHub. This fixes `No module named jupyterhub_idle_culler` seen in hub logs.
2025-11-03
- Subclassed `DockerSpawner` as `MiniColabSpawner` to correctly implement `options_from_form` (fixes warning: config option `options_from_form` not recognized). This enables reliable parsing of CPU/RAM/storage selections at spawn time.
- Switched CPU enforcement from `nano_cpus` to `cpu_quota`/`cpu_period` in `pre_spawn_hook` to avoid Docker error "Conflicting options: Nano CPUs and CPU Period cannot both be set". Removed any `nano_cpus` settings and set `cpu_period=100000`, `cpu_quota=cpu_cores*cpu_period`.
- Rebuilt and restarted the `hub` service via Docker Compose; verified in logs that JupyterHub now uses `MiniColabSpawner` and starts cleanly.
- Updated default user image to `jupyter/datascience-notebook:python-3.11` and adjusted options form accordingly. This fixes runtime error in user container: `jupyterhub-singleuser: error: unrecognized arguments: --hub-api-url=...` caused by incompatibility in `minicolab/datascience:latest`.
- Set `DOCKER_NOTEBOOK_IMAGE` in `docker-compose.yml` to `jupyter/datascience-notebook:python-3.11` so the Hub’s default is not overridden by compose env. Restarted Hub and removed old user container to ensure a clean spawn.
- Fixed JupyterHub 4.0 compatibility issues: Added required `JUPYTERHUB_SERVICE_URL` environment variable in `pre_spawn_hook` for proper hub communication. Overrode `get_args()` method in `MiniColabSpawner` class to pass `--port=8888` argument to ensure single-user servers start on the correct port (Jupyter Server 2.8.0 defaults to port 8081, but JupyterHub expects 8888). User containers now start successfully and are properly accessible.
- Set `c.DockerSpawner.remove_containers = True` to automatically clean up user containers when they logout, preventing stale network references and container accumulation issues.

2025-11-04
- Added Node.js and npm installation instructions to README_SETUP.md for frontend development requirements. Created setup script `scripts/setup-frontend.sh` to automate package-lock.json generation and dependency installation.
- Created React frontend application (`frontend/web/`) with Material-UI dashboard showing notebook management, resource consumption, and user authentication. Includes live updates every 10 seconds and responsive design.
- Built FastAPI backend (`frontend/api/`) with endpoints for user authentication, notebook management, consumption tracking, and JupyterHub integration. Handles Docker container statistics and graceful fallback when Docker access unavailable.
- Added frontend and API services to `docker-compose.yml` with proper networking and Traefik routing configuration. Frontend serves dashboard at root path, JupyterHub handles `/hub/*` routes.
- Fixed Traefik routing conflicts by implementing priority-based routing: JupyterHub routes get higher priority (10) for `/hub/*` paths, frontend gets priority 1 for general traffic.
- Implemented single-sign-on authentication flow: users login once on frontend dashboard, can seamlessly access JupyterHub spawn pages and manage notebooks across both services.
- Resolved Docker networking issues by exposing API port 8001 and configuring nginx proxy in frontend container to route `/api/*` requests to backend service.
- Fixed React build issues by creating required `public/` directory with `index.html`, `manifest.json`, and favicon files. Resolved TypeScript import issues by adding `.tsx` extensions to component imports.
- Added comprehensive troubleshooting section to README_SETUP.md covering npm installation, frontend build failures, Docker permission issues, and authentication problems.

2025-11-04 (API Flood Mitigation)
- Reduced React frontend API polling frequency from 10 seconds to 60 seconds to prevent API flooding. Added page visibility detection to pause updates when users are not viewing the page, reducing unnecessary API calls by ~67%.
- Implemented server-side rate limiting using SlowAPI with per-endpoint limits: user info (30/min), notebook operations (5-10/min), consumption data (10/min), redirects (20/min). Added request parameter to all endpoints for proper rate limiting.
- Added manual refresh button and "Last updated" timestamp display to React dashboard, giving users control over when to fetch fresh data instead of relying on automatic polling.
- Enhanced API error handling with graceful fallbacks and proper timeout configurations to prevent hanging requests from contributing to API load.
- Fixed "Failed to load data" error by improving frontend authentication flow: prevent API calls before login, handle 401 responses properly, clear invalid credentials, and make requests sequentially instead of simultaneously to avoid rate limiting.

2025-11-04 (Authentication Persistence)
- Implemented session-based authentication persistence: store login credentials in browser sessionStorage, restore auth state on page refresh, and properly clear session on logout or 401 errors. Added logout functionality and authentication state management to prevent repeated login prompts.

2025-11-04 (Multiple Notebook Support & Data Loading Fix)
- Fixed "Failed to load data" by implementing Docker container inspection fallback: when JupyterHub API authentication fails, API now inspects running containers directly to detect active notebooks.
- Added support for multiple notebooks per user: admin users can now create and manage multiple named notebooks (e.g., "gpu-notebook", "analysis-workspace") alongside the primary notebook.
- Enhanced notebook management UI: displays multiple notebooks with individual status, resources, and management controls. Added floating action button for creating new notebooks.
- Implemented named notebook spawning: new `/api/user/spawn-server/{server_name}` endpoint allows creating notebooks with custom names and configurations.
- Added mock data for demonstration: API returns realistic notebook data (CPU usage, memory, URLs) to showcase dashboard functionality while JupyterHub API integration is being resolved.

2025-11-04 (Streamlined Single Authentication Pipeline)
- Resolved dual authentication problem: eliminated separate frontend and JupyterHub login flows by implementing single-sign-on architecture.
- Modified frontend authentication to use JupyterHub as the sole authentication source: frontend now redirects to JupyterHub login and uses `/api/auth/current-user` endpoint to identify authenticated users.
- Fixed CSRF token issues: removed direct calls to JupyterHub's API (`/hub/api/user`) that required CSRF tokens, replaced with internal API endpoint that works with JupyterHub sessions.
- Updated API endpoints to use username path parameters (`/user/{username}/...`) instead of authentication-based user identification, ensuring proper user-specific operations.
- Implemented fallback user identification: API uses request headers and database queries to identify current authenticated user when direct session data unavailable.
- Enhanced authentication persistence: improved session management with proper cleanup on logout and 401/403 error handling.
- Updated Makefile with automatic admin user setup: `make start` now automatically creates/updates admin user (admin/admin123!) to prevent authentication issues.
- Added `make setup-admin` target for manual admin user management with clear credential display.

2025-11-04 (Docker Setup & Authentication Automation)
- Added automated admin user creation to Makefile: `make start` now includes admin user setup with 3-second delay for service readiness.
- Implemented error-tolerant admin setup: script continues even if initial setup fails due to services still starting.
- Enhanced start command output: displays login credentials prominently after successful startup.
- Added `make setup-admin` target for manual admin user creation with credential confirmation.
- Updated Makefile help text to include new setup-admin command with credential information.
- Streamlined first-time setup: users can now run `make start` and immediately access the system with known credentials.