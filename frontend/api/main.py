"""
Mini-Colab Frontend API
FastAPI service for user dashboard and notebook management
"""

from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import requests
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pydantic import BaseModel
import docker
import secrets
import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt
from typing import Any

app = FastAPI(title="Mini-Colab API", version="1.0.0")

# Rate limiting to prevent API flooding
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://localhost"],  # React dev server + production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBasic()

# Configuration
JUPYTERHUB_URL = os.getenv("JUPYTERHUB_URL", "http://jupyterhub:8081")
JUPYTERHUB_API_TOKEN = os.getenv("JUPYTERHUB_API_TOKEN", "")
DOCKER_NETWORK = os.getenv("DOCKER_NETWORK_NAME", "minicolab-net")

# Database configuration
DB_HOST = os.getenv("POSTGRES_HOST", "postgres")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "minicolab")
DB_USER = os.getenv("POSTGRES_USER", "minicolab_admin")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "secure_postgres_password_2025!")

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )


# Docker client for container inspection (optional)
try:
    docker_client = docker.from_env()
    docker_available = True
except Exception:
    docker_client = None
    docker_available = False

# Models
class UserInfo(BaseModel):
    name: str
    admin: bool
    created: Optional[datetime]
    last_activity: Optional[datetime]

class NotebookInfo(BaseModel):
    name: str
    ready: bool
    pending: Optional[str]
    url: Optional[str]
    progress_url: Optional[str]
    started: Optional[datetime]
    user_options: Optional[Dict]
    container_id: Optional[str]
    cpu_usage: Optional[float]
    memory_usage: Optional[float]
    memory_limit: Optional[int]

class ConsumptionStats(BaseModel):
    total_notebooks: int
    active_notebooks: int
    total_cpu_cores: int
    total_memory_gb: float
    storage_used_gb: float
    storage_quota_gb: float

# Helper functions

def get_container_stats(container_name: str) -> Dict:
    """Get CPU and memory stats for a container"""
    if not docker_available or docker_client is None:
        return {"cpu_usage": None, "memory_usage": None, "memory_limit": None}

    try:
        container = docker_client.containers.get(container_name)
        stats = container.stats(stream=False)

        # Extract CPU usage percentage
        cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - stats['precpu_stats']['cpu_usage']['total_usage']
        system_delta = stats['cpu_stats']['system_cpu_usage'] - stats['precpu_stats']['system_cpu_usage']
        cpu_percent = (cpu_delta / system_delta) * 100 if system_delta > 0 else 0

        # Extract memory usage
        memory_usage = stats['memory_stats']['usage'] / (1024**3)  # GB
        memory_limit = stats['memory_stats']['limit'] / (1024**3) if 'limit' in stats['memory_stats'] else None

        return {
            "cpu_usage": round(cpu_percent, 2),
            "memory_usage": round(memory_usage, 2),
            "memory_limit": memory_limit
        }
    except Exception:
        return {"cpu_usage": None, "memory_usage": None, "memory_limit": None}

def get_jupyterhub_user_info(username: str) -> Dict:
    """Get user information from JupyterHub API"""
    try:
        headers = {"Authorization": f"token {JUPYTERHUB_API_TOKEN}"} if JUPYTERHUB_API_TOKEN else {}
        response = requests.get(f"{JUPYTERHUB_URL}/hub/api/users/{username}", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        return {}
    except Exception as e:
        print(f"Error getting user info: {e}")
        return {}

def get_user_servers(username: str) -> List[Dict]:
    """Get user's running servers from JupyterHub API"""
    servers = []

    try:
        headers = {"Authorization": f"token {JUPYTERHUB_API_TOKEN}"} if JUPYTERHUB_API_TOKEN else {}
        if not headers:
            print("Warning: No JupyterHub API token configured")
            return servers

        response = requests.get(f"{JUPYTERHUB_URL}/hub/api/users/{username}/servers", headers=headers, timeout=10)
        if response.status_code == 200:
            real_servers = response.json()
            for server_name, server_info in real_servers.items():
                # Get container stats if server is ready
                container_stats = {}
                if server_info.get("ready"):
                    # Try to find container by name pattern
                    container_name = f"jupyter-{username}"
                    if server_name:
                        container_name = f"jupyter-{username}-{server_name.replace('/', '-')}"
                    container_stats = get_container_stats(container_name)

                servers.append({
                    "name": server_name,
                    "ready": server_info.get("ready", False),
                    "pending": server_info.get("pending"),
                    "url": server_info.get("url"),
                    "progress_url": server_info.get("progress_url"),
                    "started": server_info.get("started"),
                    "user_options": server_info.get("user_options", {}),
                    "container_id": f"jupyter-{username}" if not server_name else f"jupyter-{username}-{server_name}",
                    "cpu_usage": container_stats.get("cpu_usage"),
                    "memory_usage": container_stats.get("memory_usage"),
                    "memory_limit": container_stats.get("memory_limit")
                })
        else:
            print(f"JupyterHub API returned {response.status_code} for user {username}")
    except Exception as e:
        print(f"JupyterHub API failed for {username}: {e}")

    return servers

# API Endpoints
@app.get("/")
async def root():
    """API root endpoint"""
    return {"message": "Mini-Colab API", "version": "1.0.0"}

@app.get("/user/{username}/info")
@limiter.limit("200/minute")  # 200 requests per minute for user info
async def get_user_info(request: Request, username: str):
    """Get user information"""
    # Since requests come through authenticated frontend, trust the username
    user_info = get_jupyterhub_user_info(username)
    return {
        "name": username,
        "admin": username == "admin",  # For now, only admin user has admin rights
        "created": user_info.get("created"),
        "last_activity": user_info.get("last_activity")
    }

@app.get("/auth/current-user")
async def get_current_user_info(request: Request):
    """Get current authenticated user info from JupyterHub headers"""
    # JupyterHub sets various headers when proxying authenticated requests
    # Try to extract user info from headers or use a default approach

    # Check for common JupyterHub headers
    user = None

    # Try different header names that JupyterHub might set
    for header_name in ['X-JupyterHub-User', 'Remote-User', 'X-Forwarded-User']:
        if header_name in request.headers:
            user = request.headers[header_name]
            break

    # If no header found, try to get from database (less secure but works)
    if not user:
        # This is a fallback - in production you'd want proper header-based auth
        try:
            # Check if there are any active users in the last few minutes
            conn = get_db_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT name FROM users
                WHERE last_activity > NOW() - INTERVAL '10 minutes'
                ORDER BY last_activity DESC
                LIMIT 1
            """)
            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result:
                user = result['name']
        except Exception as e:
            print(f"Error getting current user: {e}")

    if user:
        user_info = get_jupyterhub_user_info(user)
        return {
            "name": user,
            "admin": user == "admin",
            "created": user_info.get("created"),
            "last_activity": user_info.get("last_activity")
        }
    else:
        raise HTTPException(status_code=401, detail="No authenticated user found")

@app.get("/user/{username}/notebooks", response_model=List[NotebookInfo])
@limiter.limit("200/minute")  # 200 requests per minute for notebook list
async def get_user_notebooks(request: Request, username: str):
    """Get user's running notebooks"""
    servers = get_user_servers(username)
    return servers

@app.post("/user/{username}/notebooks/{server_name}/start")
@limiter.limit("5/minute")  # 5 notebook starts per minute
async def start_notebook(request: Request, username: str, server_name: str):
    """Start a notebook server"""
    try:
        headers = {"Authorization": f"token {JUPYTERHUB_API_TOKEN}"} if JUPYTERHUB_API_TOKEN else {}
        response = requests.post(
            f"{JUPYTERHUB_URL}/hub/api/users/{username}/servers/{server_name}",
            headers=headers
        )

        if response.status_code in [201, 202]:
            return {"message": "Notebook start initiated", "server_name": server_name}
        else:
            raise HTTPException(status_code=response.status_code, detail=response.text)
    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Failed to start notebook: {str(e)}")

@app.delete("/user/{username}/notebooks/{server_name}")
@limiter.limit("5/minute")  # 5 notebook stops per minute
async def stop_notebook(request: Request, username: str, server_name: str):
    """Stop a notebook server"""
    try:
        headers = {"Authorization": f"token {JUPYTERHUB_API_TOKEN}"} if JUPYTERHUB_API_TOKEN else {}
        response = requests.delete(
            f"{JUPYTERHUB_URL}/hub/api/users/{username}/servers/{server_name}",
            headers=headers
        )

        if response.status_code == 204:
            return {"message": "Notebook stopped successfully", "server_name": server_name}
        else:
            raise HTTPException(status_code=response.status_code, detail=response.text)
    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop notebook: {str(e)}")

@app.get("/user/{username}/consumption", response_model=ConsumptionStats)
@limiter.limit("200/minute")  # 200 consumption requests per minute
async def get_consumption(request: Request, username: str):
    """Get user's consumption statistics"""
    servers = get_user_servers(username)

    total_notebooks = len(servers)
    active_notebooks = len([s for s in servers if s["ready"]])

    total_cpu = sum([s.get("user_options", {}).get("cpu", 0) for s in servers if s["ready"]])
    total_memory = sum([s.get("user_options", {}).get("mem", 0) for s in servers if s["ready"]])  # Already in GB

    # Storage calculation (simplified - would need proper quota tracking)
    storage_quota = sum([s.get("user_options", {}).get("home_quota", 0) for s in servers])  # Already in GB
    storage_used = 0  # Would need to implement actual storage tracking

    return {
        "total_notebooks": total_notebooks,
        "active_notebooks": active_notebooks,
        "total_cpu_cores": total_cpu,
        "total_memory_gb": total_memory,
        "storage_used_gb": storage_used,
        "storage_quota_gb": storage_quota
    }

@app.get("/user/{username}/redirect")
@limiter.limit("20/minute")  # 20 redirect requests per minute
async def get_notebook_redirect(request: Request, username: str):
    """Get redirect URL for the user's primary notebook"""
    servers = get_user_servers(username)

    # Find the primary server (usually empty string name)
    primary_server = next((s for s in servers if s["name"] == ""), None)
    if not primary_server or not primary_server["ready"]:
        raise HTTPException(status_code=404, detail="No active notebook found")

    # Return the redirect URL
    redirect_url = primary_server["url"]
    if redirect_url:
        return {"redirect_url": redirect_url}
    else:
        raise HTTPException(status_code=404, detail="Notebook URL not available")

@app.get("/user/{username}/jupyterhub-url")
@limiter.limit("30/minute")  # 30 auth URL requests per minute
async def get_jupyterhub_url(request: Request, username: str):
    """Get the JupyterHub URL for redirection"""
    return {"jupyterhub_url": "https://localhost/hub"}

@app.post("/user/{username}/spawn-redirect")
@limiter.limit("50/minute")  # 50 spawn redirects per minute
async def spawn_and_redirect(request: Request, username: str):
    """Start a notebook server and redirect to JupyterHub spawn page"""
    try:
        # First check if user already has a primary server running
        servers = get_user_servers(username)
        primary_server = next((s for s in servers if s["name"] == ""), None)

        if primary_server and primary_server["ready"]:
            # Primary server is already running, redirect to notebook
            return {"action": "redirect", "url": primary_server["url"]}
        elif primary_server and primary_server["pending"]:
            # Server is starting, redirect to spawn progress
            return {"action": "redirect", "url": "https://localhost/hub/spawn-pending"}
        else:
            # No primary server, redirect to spawn page to create one
            return {"action": "redirect", "url": "https://localhost/hub/spawn"}
    except Exception as e:
        print(f"Error in spawn redirect: {e}")
        return {"action": "redirect", "url": "https://localhost/hub/spawn"}

@app.post("/user/{username}/spawn-server/{server_name}")
@limiter.limit("20/minute")  # 20 server spawns per minute
async def spawn_named_server(request: Request, username: str, server_name: str):
    """Start a named notebook server"""
    try:
        # Check if this server already exists
        servers = get_user_servers(username)
        existing_server = next((s for s in servers if s["name"] == server_name), None)

        if existing_server and existing_server["ready"]:
            # Server is already running
            return {"action": "redirect", "url": existing_server["url"]}
        elif existing_server and existing_server["pending"]:
            # Server is starting
            return {"action": "redirect", "url": "https://localhost/hub/spawn-pending"}
        else:
            # Redirect to spawn page for this specific server
            return {"action": "redirect", "url": f"https://localhost/hub/spawn/{server_name}"}
    except Exception as e:
        print(f"Error spawning server {server_name}: {e}")
        return {"action": "redirect", "url": "https://localhost/hub/spawn"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
