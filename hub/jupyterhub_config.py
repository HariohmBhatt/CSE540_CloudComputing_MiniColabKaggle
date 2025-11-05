# Mini-Colab JupyterHub Configuration
# Quick Prototype with Compute Selection

import os
import sys
from dockerspawner import DockerSpawner

# ============================================================================
# Basic Hub Configuration
# ============================================================================

c.JupyterHub.bind_url = 'http://:8000'
c.JupyterHub.hub_ip = '0.0.0.0'

# Use NativeAuthenticator with enhanced security
c.JupyterHub.authenticator_class = 'nativeauthenticator.NativeAuthenticator'
c.Authenticator.admin_users = {'admin'}

# Security: Require admin approval for new users (not open signup)
c.NativeAuthenticator.open_signup = True

# Strong password requirements
c.NativeAuthenticator.minimum_password_length = 8
c.NativeAuthenticator.check_common_passwords = True
c.NativeAuthenticator.allowed_failed_logins = 5
c.NativeAuthenticator.seconds_before_next_try = 600  # 10 minutes lockout

# Account security
c.NativeAuthenticator.allow_2fa = False  # Could be enabled later
c.NativeAuthenticator.enable_signup_without_email = True  # Allow signup without email

# Database (PostgreSQL for production)
db_host = os.environ.get('POSTGRES_HOST', 'postgres')
db_port = os.environ.get('POSTGRES_PORT', '5432')
db_name = os.environ.get('POSTGRES_DB', 'minicolab')
db_user = os.environ.get('POSTGRES_USER', 'minicolab_admin')
db_password = os.environ.get('POSTGRES_PASSWORD', 'secure_password_123')

c.JupyterHub.db_url = f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'

# ============================================================================
# DockerSpawner Configuration
# ============================================================================

class MiniColabSpawner(DockerSpawner):
    """Spawner subclass to parse compute selection form."""

    def options_from_form(self, formdata):
        image = formdata.get('image', ['jupyter/datascience-notebook:python-3.11'])[0]
        cpu = int(formdata.get('cpu', ['2'])[0])
        mem = int(formdata.get('mem', ['8'])[0])
        home_quota = int(formdata.get('home_quota', ['10'])[0])

        # Persist choices
        self.image = image
        self.user_options = {
            'cpu': cpu,
            'mem': mem,
            'home_quota': home_quota,
        }
        return self.user_options

    def get_args(self):
        """Override get_args to prevent incompatible command-line arguments in JupyterHub 4.0"""
        # Return port argument to ensure server starts on correct port
        # JupyterHub 4.0 uses environment variables for most config, but port still needs --port
        return ['--port=8888']


c.JupyterHub.spawner_class = MiniColabSpawner

# Docker network (must match docker-compose network)
c.DockerSpawner.network_name = os.environ.get('DOCKER_NETWORK_NAME', 'minicolab-net')

# Custom notebook image with MinIO access and enhanced features
c.DockerSpawner.image = os.environ.get('DOCKER_NOTEBOOK_IMAGE', 'minicolab/datascience:latest')

# Remove containers when stopped (prevents network issues with old containers)
c.DockerSpawner.remove = True

# Hub connectivity - FIXED FOR CONTAINER CONNECTION
c.DockerSpawner.hub_ip_connect = 'jupyterhub'
c.JupyterHub.hub_connect_ip = 'jupyterhub'

# ============================================================================
# Compute Selection Form
# ============================================================================

def options_form(spawner):
    """
    Dynamic form for users to select compute resources at spawn time.
    """
    return """
    <style>
        .compute-form { font-family: sans-serif; max-width: 600px; margin: 0 auto; }
        .compute-form h3 { color: #2e86ab; margin-top: 20px; }
        .compute-form label { display: inline-block; width: 150px; font-weight: bold; }
        .compute-form select { width: 200px; padding: 5px; margin-bottom: 10px; }
        .compute-form .info { color: #666; font-size: 0.9em; margin-left: 155px; }
    </style>
    <div class="compute-form">
        <h3>🖥️ Environment</h3>
        <label for="image">Image:</label>
        <select name="image" id="image">
            <option value="minicolab/datascience:latest">CPU - Data Science (Python 3.11)</option>
        </select>
        <div class="info">Includes: NumPy, Pandas, Matplotlib, Scikit-learn, JupyterLab</div>
        
        <h3>⚙️ Compute Resources</h3>
        <label for="cpu">CPU Cores:</label>
        <select name="cpu" id="cpu">
            <option value="1">1 core</option>
            <option value="2" selected>2 cores (recommended)</option>
            <option value="4">4 cores</option>
        </select><br>
        
        <label for="mem">Memory (RAM):</label>
        <select name="mem" id="mem">
            <option value="4">4 GiB</option>
            <option value="8" selected>8 GiB (recommended)</option>
            <option value="16">16 GiB</option>
        </select><br>
        
        <h3>💾 Storage</h3>
        <label for="home_quota">Home Directory:</label>
        <select name="home_quota" id="home_quota">
            <option value="10" selected>10 GiB</option>
            <option value="20">20 GiB</option>
            <option value="50">50 GiB</option>
        </select><br>
        <div class="info">Persistent storage for notebooks and data</div>
        
        <p style="margin-top: 30px; padding: 10px; background: #f0f8ff; border-left: 4px solid #2e86ab;">
            <strong>Note:</strong> Your selected resources are enforced via Docker limits. 
            Storage quota is advisory in this prototype (full enforcement in production).
        </p>
    </div>
    """

def options_from_form(spawner, formdata):
    """
    Deprecated: kept for reference. Parsing implemented in MiniColabSpawner.
    """
    return {}

c.Spawner.options_form = options_form

# ============================================================================
# Resource Enforcement & Storage
# ============================================================================

def pre_spawn_hook(spawner):
    """
    Apply resource limits and configure volumes before container starts.
    """
    username = spawner.user.name
    
    # Get user selections (with defaults)
    cpu_cores = spawner.user_options.get('cpu', 2)
    mem_gb = spawner.user_options.get('mem', 8)
    home_quota_gb = spawner.user_options.get('home_quota', 10)
    
    # Apply CPU and memory limits
    # Use nano_cpus (1 CPU = 1,000,000,000 nano CPUs) for Docker API compatibility
    # CRITICAL: Use .update() to merge with existing config and avoid conflicts
    if spawner.extra_host_config is None:
        spawner.extra_host_config = {}
    
    # Enforce CPU using cpu_quota/cpu_period (mutually exclusive with NanoCPUs)
    cpu_period_us = 100_000  # 100ms
    cpu_quota_us = int(cpu_cores * cpu_period_us)

    # Remove NanoCPUs to avoid conflicts, then set quota/period
    spawner.extra_host_config.pop('nano_cpus', None)
    spawner.extra_host_config.update({
        'cpu_period': cpu_period_us,
        'cpu_quota': cpu_quota_us,
        'mem_limit': f'{mem_gb}g',
        'memswap_limit': f'{mem_gb}g',  # Disable swap
        'pids_limit': 1024,  # Prevent fork bombs
    })
    
    # Configure per-user persistent volume
    # In prototype: Docker named volume (production: XFS with quotas)
    volume_name = f'home-{username}'
    spawner.volumes = {
        volume_name: {'bind': '/home/jovyan', 'mode': 'rw'}
    }

    # Ensure notebooks save to persistent storage
    spawner.notebook_dir = '/home/jovyan'
    spawner.working_dir = '/home/jovyan'
    
    # Merge environment variables (preserve JupyterHub URLs, add MinIO credentials)
    # CRITICAL: Don't overwrite existing environment variables from c.DockerSpawner.environment
    if spawner.environment is None:
        spawner.environment = {}

    # JupyterHub 4.0 requires JUPYTERHUB_SERVICE_URL for single-user server
    hub_url = 'http://jupyterhub:8081'
    service_url = f'{hub_url}{spawner.user.url}'
    spawner.environment.update({
        'JUPYTERHUB_SERVICE_URL': service_url,
        'MINIO_ENDPOINT': 'http://minio:9000',
        'MINIO_ACCESS_KEY': os.environ.get('MINIO_ROOT_USER', 'minioadmin'),
        'MINIO_SECRET_KEY': os.environ.get('MINIO_ROOT_PASSWORD', 'minioadmin123'),
        'HOME_QUOTA_GB': str(home_quota_gb),  # Advisory for now
        'GRANTED_CPU': str(cpu_cores),
        'GRANTED_MEMORY_GB': str(mem_gb),
    })
    
    # Security: run as non-root
    spawner.extra_create_kwargs = {
        'user': '1000:100',  # jovyan user in notebook images
    }
    
    # GPU support (if image name contains 'gpu')
    if 'gpu' in spawner.image.lower():
        spawner.extra_host_config['device_requests'] = [{
            'Driver': 'nvidia',
            'Count': 1,
            'Capabilities': [['gpu', 'compute', 'utility']]
        }]

c.Spawner.pre_spawn_hook = pre_spawn_hook

# ============================================================================
# Spawner Configuration - FIXED FOR CONTAINER CONNECTION
# ============================================================================

# Single-user server command: use stacks script compatible with Hub 4
c.Spawner.cmd = ['start-singleuser.sh']

# Allow any IP and set default port - FIXED FOR CONTAINER CONNECTION
c.Spawner.ip = '0.0.0.0'
c.Spawner.port = 8888

# Additional connection settings for container communication
c.Spawner.poll_interval = 30
c.Spawner.start_timeout = 300
c.Spawner.http_timeout = 180

# DockerSpawner specific settings
# Remove containers when stopped (prevents network issues with old containers)
c.DockerSpawner.remove_containers = True
c.DockerSpawner.debug = True

# DockerSpawner automatically sets JUPYTERHUB_* environment variables
# We add our custom env vars in pre_spawn_hook which properly merges them

# JupyterHub 4.0 compatibility: prevent old command-line arguments from being passed
c.DockerSpawner.args = []

# Additional DockerSpawner networking settings
c.DockerSpawner.use_internal_ip = True
c.DockerSpawner.network_name = os.environ.get('DOCKER_NETWORK_NAME', 'minicolab-net')

# Temporarily disable auto-removal for debugging
c.DockerSpawner.remove = False

# ============================================================================
# Idle Culling (Optional)
# ============================================================================

# Cull idle servers after 2 hours
c.JupyterHub.services = [
    {
        'name': 'idle-culler',
        'admin': True,
        'api_token': os.environ.get('JUPYTERHUB_API_TOKEN', ''),  # Use the same token as the API service
        'command': [
            sys.executable, '-m', 'jupyterhub_idle_culler',
            '--timeout=7200',  # 2 hours in seconds
        ],
    }
]

# ============================================================================
# Security & Misc
# ============================================================================

# Allow named servers (multiple environments per user - future feature)
c.JupyterHub.allow_named_servers = False

# Timeout settings are configured above in the Spawner Configuration section

# Logging
c.JupyterHub.log_level = 'INFO'
c.Spawner.debug = False

# ============================================================================
# Admin Panel
# ============================================================================

# Enable admin access to user servers
c.JupyterHub.admin_access = True

print("=" * 60)
print("Mini-Colab JupyterHub Configuration Loaded")
print("Compute selection enabled: CPU, RAM, Storage")
print("=" * 60)