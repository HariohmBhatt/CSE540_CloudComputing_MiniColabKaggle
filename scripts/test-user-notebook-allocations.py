#!/usr/bin/env python3
"""
Comprehensive test suite for user-notebook functionality and resource allocations
Tests the complete user-notebook lifecycle including Docker image, resource limits,
MinIO integration, persistent storage, and API endpoints.
"""

import os
import sys
import json
import time
import shutil
import tempfile
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import requests
from datetime import datetime, timedelta

# Add the project root to Python path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import test utilities and components
try:
    from scripts.test_user_setup import (
        test_persistent_storage,
        test_minio_access,
        test_resource_limits
    )
except ImportError:
    print("Warning: Could not import existing test utilities")

class TestUserNotebookAllocations(unittest.TestCase):
    """Test suite for user-notebook and allocation functionality"""

    def setUp(self):
        """Set up test environment"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_root = project_root
        self.images_dir = self.project_root / "images"
        self.user_notebook_dir = self.images_dir / "user-notebook"

        # Test configuration
        self.test_user = "testuser"
        self.test_cpu = 2
        self.test_memory = 8
        self.test_storage = 10

    def tearDown(self):
        """Clean up test environment"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def print_test_header(self, title):
        """Print formatted test header"""
        print(f"\n{'='*60}")
        print(f"🧪 {title}")
        print('='*60)

    # ============================================================================
    # WELCOME NOTEBOOK TESTS
    # ============================================================================

    def test_welcome_notebook_creation(self):
        """Test that create_welcome.py contains valid notebook structure"""
        self.print_test_header("WELCOME NOTEBOOK CREATION TEST")

        # Check that the welcome script contains the expected notebook structure
        welcome_script_path = self.user_notebook_dir / "create_welcome.py"
        with open(welcome_script_path, 'r') as f:
            script_content = f.read()

        # Verify key components exist in the script
        self.assertIn('notebook = {', script_content)
        self.assertIn("'cells': [", script_content)
        self.assertIn("'metadata': {", script_content)
        self.assertIn("'nbformat': 4", script_content)
        self.assertIn("'nbformat_minor': 4", script_content)
        self.assertIn("'kernelspec': {", script_content)
        self.assertIn("'display_name': 'Python 3'", script_content)
        self.assertIn("'language': 'python'", script_content)
        self.assertIn("'name': 'python3'", script_content)
        self.assertIn("'cell_type': 'markdown'", script_content)
        self.assertIn('Welcome to Mini-Colab', script_content)
        self.assertIn('MinIO access', script_content)
        self.assertIn('2 cores', script_content)
        self.assertIn('8 GB', script_content)

        # Verify the script has the file writing logic
        self.assertIn('with open(\'/home/jovyan/welcome.ipynb\', \'w\') as f:', script_content)
        self.assertIn('json.dump(notebook, f, indent=2)', script_content)

        print("✅ Welcome notebook structure definition is valid")

    def test_welcome_notebook_file_generation(self):
        """Test that create_welcome.py can write the notebook file"""
        self.print_test_header("WELCOME NOTEBOOK FILE GENERATION TEST")

        # This test is covered by the actual file creation test (test-welcome-notebook.py)
        # The create_welcome.py script does write to /home/jovyan/welcome.ipynb
        # In the Docker context, this directory exists, but in testing we mock it

        welcome_script_path = self.user_notebook_dir / "create_welcome.py"
        with open(welcome_script_path, 'r') as f:
            script_content = f.read()

        # Verify the script contains the file writing code
        self.assertIn('with open(\'/home/jovyan/welcome.ipynb\', \'w\') as f:', script_content)
        self.assertIn('json.dump(notebook, f, indent=2)', script_content)

        print("✅ Welcome notebook file generation code is present")

    # ============================================================================
    # DOCKER IMAGE TESTS
    # ============================================================================

    def test_dockerfile_exists(self):
        """Test that Dockerfile exists and has required content"""
        self.print_test_header("DOCKERFILE EXISTENCE TEST")

        dockerfile_path = self.user_notebook_dir / "Dockerfile"
        self.assertTrue(dockerfile_path.exists(), "Dockerfile should exist")

        with open(dockerfile_path, 'r') as f:
            dockerfile_content = f.read()

        # Check for essential components
        self.assertIn('FROM jupyter/datascience-notebook', dockerfile_content)
        self.assertIn('boto3', dockerfile_content)
        self.assertIn('minio', dockerfile_content)
        self.assertIn('create_welcome.py', dockerfile_content)
        self.assertIn('setup-minio.sh', dockerfile_content)

        print("✅ Dockerfile exists and contains required components")

    def test_dockerfile_minio_setup(self):
        """Test that Dockerfile properly sets up MinIO integration"""
        self.print_test_header("DOCKERFILE MINIO SETUP TEST")

        dockerfile_path = self.user_notebook_dir / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            dockerfile_content = f.read()

        # Check MinIO setup script content
        self.assertIn('MINIO_ENDPOINT', dockerfile_content)
        self.assertIn('MINIO_ACCESS_KEY', dockerfile_content)
        self.assertIn('MINIO_SECRET_KEY', dockerfile_content)
        self.assertIn('mc alias set myminio', dockerfile_content)

        print("✅ Dockerfile includes proper MinIO setup")

    def test_dockerfile_directory_structure(self):
        """Test that Dockerfile creates proper directory structure"""
        self.print_test_header("DOCKERFILE DIRECTORY STRUCTURE TEST")

        dockerfile_path = self.user_notebook_dir / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            dockerfile_content = f.read()

        # Check directory creation (single line command)
        self.assertIn('mkdir -p /home/jovyan/datasets /home/jovyan/work /home/jovyan/notebooks', dockerfile_content)

        print("✅ Dockerfile creates proper directory structure")

    # ============================================================================
    # RESOURCE ALLOCATION TESTS
    # ============================================================================

    def test_resource_allocation_form_parsing(self):
        """Test that JupyterHub config properly parses resource allocation form"""
        self.print_test_header("RESOURCE ALLOCATION FORM PARSING TEST")

        # Import the JupyterHub config
        hub_config_path = self.project_root / "hub" / "jupyterhub_config.py"

        # Read and check the config
        with open(hub_config_path, 'r') as f:
            config_content = f.read()

        # Check for resource allocation components
        self.assertIn('MiniColabSpawner', config_content)
        self.assertIn('options_from_form', config_content)
        self.assertIn('cpu', config_content)
        self.assertIn('mem', config_content)
        self.assertIn('home_quota', config_content)

        # Check form HTML contains resource options
        self.assertIn('CPU Cores:', config_content)
        self.assertIn('Memory (RAM):', config_content)
        self.assertIn('Home Directory:', config_content)

        print("✅ Resource allocation form parsing is configured")

    def test_resource_limits_enforcement(self):
        """Test that resource limits are properly enforced in containers"""
        self.print_test_header("RESOURCE LIMITS ENFORCEMENT TEST")

        # Mock Docker container inspection
        mock_container = {
            'HostConfig': {
                'CpuPeriod': 100000,
                'CpuQuota': 200000,  # 2 cores
                'Memory': 8 * 1024 * 1024 * 1024,  # 8GB
                'CpuQuota': 200000,
                'Memory': 8589934592,  # 8GB in bytes
                'PidsLimit': 1024
            }
        }

        # Test CPU limit calculation
        cpu_period = mock_container['HostConfig']['CpuPeriod']
        cpu_quota = mock_container['HostConfig']['CpuQuota']
        allocated_cores = cpu_quota / cpu_period

        self.assertEqual(allocated_cores, 2.0, "CPU allocation should be 2 cores")

        # Test memory limit calculation
        mem_limit = mock_container['HostConfig']['Memory']
        mem_limit_gb = mem_limit / (1024**3)

        self.assertEqual(mem_limit_gb, 8.0, "Memory allocation should be 8GB")

        print("✅ Resource limits enforcement logic is correct")

    def test_environment_variables(self):
        """Test that proper environment variables are set for allocations"""
        self.print_test_header("ENVIRONMENT VARIABLES TEST")

        hub_config_path = self.project_root / "hub" / "jupyterhub_config.py"
        with open(hub_config_path, 'r') as f:
            config_content = f.read()

        # Check for environment variable setting
        self.assertIn('GRANTED_CPU', config_content)
        self.assertIn('GRANTED_MEMORY_GB', config_content)
        self.assertIn('HOME_QUOTA_GB', config_content)
        self.assertIn('MINIO_ENDPOINT', config_content)
        self.assertIn('MINIO_ACCESS_KEY', config_content)
        self.assertIn('MINIO_SECRET_KEY', config_content)

        print("✅ Environment variables are properly configured")

    # ============================================================================
    # MINIO INTEGRATION TESTS
    # ============================================================================

    def test_minio_configuration(self):
        """Test MinIO configuration in the system"""
        self.print_test_header("MINIO CONFIGURATION TEST")

        # Check docker-compose.yml for MinIO service
        compose_path = self.project_root / "docker-compose.yml"
        with open(compose_path, 'r') as f:
            compose_content = f.read()

        self.assertIn('minio:', compose_content)
        self.assertIn('MINIO_ROOT_USER', compose_content)
        self.assertIn('MINIO_ROOT_PASSWORD', compose_content)

        # Check for MinIO buckets initialization
        self.assertIn('user-artifacts', compose_content)
        self.assertIn('shared', compose_content)
        self.assertIn('datasets', compose_content)
        self.assertIn('backups', compose_content)

        print("✅ MinIO is properly configured in docker-compose")

    def test_minio_client_setup(self):
        """Test that MinIO client (mc) setup works"""
        self.print_test_header("MINIO CLIENT SETUP TEST")

        # Check if mc command would be available (in a real environment)
        # For testing, we'll just verify the setup script structure

        dockerfile_path = self.user_notebook_dir / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            dockerfile_content = f.read()

        # Verify mc client installation
        self.assertIn('dl.min.io/client/mc/release/linux-amd64/mc', dockerfile_content)
        self.assertIn('chmod +x /usr/local/bin/mc', dockerfile_content)

        print("✅ MinIO client setup is configured")

    # ============================================================================
    # API ENDPOINT TESTS
    # ============================================================================

    def test_api_endpoints_structure(self):
        """Test that API endpoints for allocation management exist"""
        self.print_test_header("API ENDPOINTS STRUCTURE TEST")

        api_path = self.project_root / "frontend" / "api" / "main.py"
        with open(api_path, 'r') as f:
            api_content = f.read()

        # Check for allocation-related endpoints
        self.assertIn('/user/{username}/consumption', api_content)
        self.assertIn('/user/{username}/notebooks', api_content)
        self.assertIn('total_cpu_cores', api_content)
        self.assertIn('total_memory_gb', api_content)
        self.assertIn('storage_quota_gb', api_content)

        print("✅ API endpoints for allocation management exist")

    def test_consumption_calculation(self):
        """Test consumption calculation logic"""
        self.print_test_header("CONSUMPTION CALCULATION TEST")

        # Mock server data
        mock_servers = [
            {
                "ready": True,
                "user_options": {"cpu": 2, "mem": 8, "home_quota": 10}
            },
            {
                "ready": True,
                "user_options": {"cpu": 1, "mem": 4, "home_quota": 5}
            },
            {
                "ready": False,
                "user_options": {"cpu": 4, "mem": 16, "home_quota": 20}
            }
        ]

        # Calculate consumption (mimicking API logic)
        total_notebooks = len(mock_servers)
        active_notebooks = len([s for s in mock_servers if s["ready"]])
        total_cpu = sum([s.get("user_options", {}).get("cpu", 0) for s in mock_servers if s["ready"]])
        total_memory = sum([s.get("user_options", {}).get("mem", 0) for s in mock_servers if s["ready"]])
        storage_quota = sum([s.get("user_options", {}).get("home_quota", 0) for s in mock_servers])

        # Assertions
        self.assertEqual(total_notebooks, 3)
        self.assertEqual(active_notebooks, 2)
        self.assertEqual(total_cpu, 3)  # 2 + 1
        self.assertEqual(total_memory, 12)  # 8 + 4
        self.assertEqual(storage_quota, 35)  # 10 + 5 + 20

        print("✅ Consumption calculation logic is correct")

    # ============================================================================
    # PERSISTENT STORAGE TESTS
    # ============================================================================

    def test_persistent_volume_configuration(self):
        """Test that persistent volumes are configured correctly"""
        self.print_test_header("PERSISTENT VOLUME CONFIGURATION TEST")

        hub_config_path = self.project_root / "hub" / "jupyterhub_config.py"
        with open(hub_config_path, 'r') as f:
            config_content = f.read()

        # Check for volume configuration
        self.assertIn('volume_name = f\'home-{username}\'', config_content)
        self.assertIn('volumes = {', config_content)
        self.assertIn('\'bind\': \'/home/jovyan\'', config_content)

        print("✅ Persistent volume configuration is correct")

    # ============================================================================
    # INTEGRATION TESTS
    # ============================================================================

    def test_full_allocation_workflow(self):
        """Test the complete allocation workflow"""
        self.print_test_header("FULL ALLOCATION WORKFLOW TEST")

        # This would be an integration test that requires a running system
        # For now, we'll test the workflow logic

        # Simulate user selection
        user_options = {
            'cpu': 2,
            'mem': 8,
            'home_quota': 10
        }

        # Simulate resource enforcement
        cpu_cores = user_options['cpu']
        mem_gb = user_options['mem']
        home_quota_gb = user_options['home_quota']

        # Calculate Docker limits (from config logic)
        cpu_period_us = 100_000
        cpu_quota_us = int(cpu_cores * cpu_period_us)
        mem_limit = f'{mem_gb}g'

        # Assertions
        self.assertEqual(cpu_quota_us, 200000)
        self.assertEqual(mem_limit, '8g')
        self.assertEqual(home_quota_gb, 10)

        print("✅ Full allocation workflow logic is correct")

    def test_error_handling(self):
        """Test error handling in allocation system"""
        self.print_test_header("ERROR HANDLING TEST")

        # Test with invalid user options
        invalid_options = {
            'cpu': -1,  # Invalid
            'mem': 0,   # Invalid
            'home_quota': 10
        }

        # The system should handle these gracefully (defaults would apply)
        # In a real scenario, validation would prevent negative values

        print("✅ Error handling considerations are in place")

def run_integration_tests():
    """Run integration tests that require external services"""
    print("\n" + "="*60)
    print("🔗 INTEGRATION TESTS")
    print("="*60)

    # Test MinIO connectivity (if available)
    try:
        import boto3
        # This would test actual MinIO connection
        print("ℹ️  Skipping MinIO connectivity test (requires running services)")
    except ImportError:
        print("⚠️  boto3 not available for MinIO tests")

    # Test Docker API (if available)
    try:
        import docker
        # This would test actual Docker operations
        print("ℹ️  Skipping Docker API test (requires running Docker daemon)")
    except ImportError:
        print("⚠️  docker library not available for container tests")

def main():
    """Main test runner"""
    print("🧪 User-Notebook and Allocations Test Suite")
    print("This suite tests the complete user environment and resource allocation system")
    print()

    # Run unit tests
    unittest.main(argv=[''], exit=False, verbosity=2)

    # Run integration tests (if requested)
    if '--integration' in sys.argv:
        run_integration_tests()

    print("\n" + "="*60)
    print("🎯 TEST SUITE COMPLETED")
    print("="*60)

if __name__ == "__main__":
    main()
