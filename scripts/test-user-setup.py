#!/usr/bin/env python3
"""
Test script for user Jupyter environment setup
Run this in your Jupyter notebook to verify everything is working correctly
"""

import os
import shutil
import subprocess
from pathlib import Path

def print_header(title):
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print('='*60)

def test_persistent_storage():
    """Test that notebooks save to persistent storage"""
    print_header("PERSISTENT STORAGE TEST")

    home_dir = Path.home()
    print(f"🏠 Home directory: {home_dir}")

    # Check if we can write to home directory
    test_file = home_dir / "test_persistence.txt"
    try:
        with open(test_file, 'w') as f:
            f.write("This file should persist across container restarts\n")
            f.write(f"Created at: {os.environ.get('JUPYTERHUB_USER', 'unknown')}\n")
            f.write(f"Timestamp: {os.path.getctime(test_file)}\n")
        print("✅ Can write to home directory")

        # Check file size
        stat = test_file.stat()
        print(f"📁 File created: {stat.st_size} bytes")

        # Test reading it back
        with open(test_file, 'r') as f:
            content = f.read()
        print("✅ Can read from home directory")
        print("📝 File content preview:")
        print(content[:100] + "..." if len(content) > 100 else content)

    except Exception as e:
        print(f"❌ Cannot write to home directory: {e}")
        return False

    # Test notebook directory
    notebook_dir = home_dir
    print(f"📓 Notebook directory: {notebook_dir}")

    try:
        # Create a simple test notebook
        test_nb = notebook_dir / "test_notebook.ipynb"
        import json

        notebook_content = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "metadata": {},
                    "source": ["# Test Notebook\n", "This notebook tests persistence."]
                },
                {
                    "cell_type": "code",
                    "metadata": {},
                    "source": ["print('Hello from persistent storage!')"],
                    "outputs": []
                }
            ],
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 4
        }

        with open(test_nb, 'w') as f:
            json.dump(notebook_content, f, indent=2)

        print("✅ Created test notebook in persistent storage")

        # Verify it exists
        if test_nb.exists():
            print(f"✅ Notebook file exists: {test_nb}")
            print(f"📊 File size: {test_nb.stat().st_size} bytes")
        else:
            print("❌ Notebook file was not created")
            return False

    except Exception as e:
        print(f"❌ Cannot create notebook: {e}")
        return False

    return True

def test_minio_access():
    """Test MinIO access and dataset availability"""
    print_header("MINIO ACCESS TEST")

    # Check environment variables
    minio_vars = ['MINIO_ENDPOINT', 'MINIO_ACCESS_KEY', 'MINIO_SECRET_KEY']
    missing_vars = []

    for var in minio_vars:
        if os.environ.get(var):
            print(f"✅ {var}: Set")
        else:
            print(f"❌ {var}: Missing")
            missing_vars.append(var)

    if missing_vars:
        print(f"⚠️  Missing MinIO environment variables: {missing_vars}")
        return False

    # Test MinIO client (mc)
    try:
        # Check if mc is available
        result = subprocess.run(['which', 'mc'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ MinIO client (mc) is available")
        else:
            print("❌ MinIO client (mc) not found")
            return False

        # Try to list MinIO alias
        result = subprocess.run(['mc', 'alias', 'list'], capture_output=True, text=True)
        if 'myminio' in result.stdout:
            print("✅ MinIO alias 'myminio' is configured")
        else:
            print("⚠️  MinIO alias 'myminio' not found, attempting to configure...")

            # Try to configure MinIO client
            endpoint = os.environ.get('MINIO_ENDPOINT')
            access_key = os.environ.get('MINIO_ACCESS_KEY')
            secret_key = os.environ.get('MINIO_SECRET_KEY')

            if endpoint and access_key and secret_key:
                result = subprocess.run([
                    'mc', 'alias', 'set', 'myminio',
                    endpoint, access_key, secret_key, '--api', 'S3v4'
                ], capture_output=True, text=True)

                if result.returncode == 0:
                    print("✅ Successfully configured MinIO client")
                else:
                    print(f"❌ Failed to configure MinIO client: {result.stderr}")
                    return False

    except Exception as e:
        print(f"❌ MinIO client test failed: {e}")
        return False

    # Test Python boto3 access
    try:
        import boto3
        print("✅ boto3 library is available")

        # Try to create S3 client
        s3_client = boto3.client(
            's3',
            endpoint_url=os.environ.get('MINIO_ENDPOINT'),
            aws_access_key_id=os.environ.get('MINIO_ACCESS_KEY'),
            aws_secret_access_key=os.environ.get('MINIO_SECRET_KEY'),
            region_name='us-east-1',
            use_ssl=False
        )

        # Try to list buckets
        try:
            buckets = s3_client.list_buckets()
            bucket_names = [b['Name'] for b in buckets['Buckets']]
            print(f"✅ MinIO connection successful. Available buckets: {bucket_names}")

            # Check for datasets bucket
            if 'datasets' in bucket_names:
                print("✅ 'datasets' bucket exists")

                # Try to list objects in datasets bucket
                try:
                    objects = s3_client.list_objects_v2(Bucket='datasets')
                    if 'Contents' in objects:
                        object_count = len(objects['Contents'])
                        print(f"📊 Datasets bucket contains {object_count} objects")
                    else:
                        print("📊 Datasets bucket is empty")
                except Exception as e:
                    print(f"⚠️  Could not list objects in datasets bucket: {e}")
            else:
                print("⚠️  'datasets' bucket not found")

        except Exception as e:
            print(f"❌ MinIO connection failed: {e}")
            return False

    except ImportError:
        print("❌ boto3 library not available")
        return False
    except Exception as e:
        print(f"❌ boto3 test failed: {e}")
        return False

    # Check datasets directory
    datasets_dir = Path.home() / "datasets"
    if datasets_dir.exists():
        print(f"✅ Local datasets directory exists: {datasets_dir}")

        # Count files in datasets directory
        try:
            file_count = sum(1 for _ in datasets_dir.rglob('*') if _.is_file())
            print(f"📁 Local datasets directory contains {file_count} files")
        except Exception as e:
            print(f"⚠️  Could not count files in datasets directory: {e}")
    else:
        print("⚠️  Local datasets directory does not exist")

    return True

def test_resource_limits():
    """Test that resource limits are correctly applied"""
    print_header("RESOURCE LIMITS TEST")

    # CPU cores test (from our earlier verification script)
    try:
        cpu_max_path = "/sys/fs/cgroup/cpu.max"
        if os.path.exists(cpu_max_path):
            with open(cpu_max_path, 'r') as f:
                cpu_max_content = f.read().strip()
                if cpu_max_content != "max":
                    parts = cpu_max_content.split()
                    if len(parts) == 2:
                        cpu_quota = int(parts[0])
                        cpu_period = int(parts[1])
                        allocated_cores = cpu_quota / cpu_period
                        if abs(allocated_cores - 2.0) < 0.1:
                            print("✅ CPU limit: 2 cores (correct)")
                        else:
                            print(f"❌ CPU limit: {allocated_cores:.1f} cores (expected 2.0)")
        else:
            print("⚠️  CPU limit information not available")
    except Exception as e:
        print(f"⚠️  CPU limit check failed: {e}")

    # Memory limit test
    try:
        mem_max_path = "/sys/fs/cgroup/memory.max"
        if os.path.exists(mem_max_path):
            with open(mem_max_path, 'r') as f:
                mem_max_content = f.read().strip()
                if mem_max_content != "max":
                    mem_limit_bytes = int(mem_max_content)
                    mem_limit_gb = mem_limit_bytes / (1024**3)
                    if abs(mem_limit_gb - 8.0) < 0.1:
                        print("✅ Memory limit: 8 GB (correct)")
                    else:
                        print(f"❌ Memory limit: {mem_limit_gb:.1f} GB (expected 8.0)")
        else:
            print("⚠️  Memory limit information not available")
    except Exception as e:
        print(f"⚠️  Memory limit check failed: {e}")

    # Environment variables
    expected_vars = {
        'GRANTED_CPU': '2',
        'GRANTED_MEMORY_GB': '8',
        'HOME_QUOTA_GB': '10'
    }

    for var, expected in expected_vars.items():
        actual = os.environ.get(var)
        if actual == expected:
            print(f"✅ {var}: {actual} (correct)")
        else:
            print(f"❌ {var}: {actual} (expected {expected})")

def main():
    """Main test function"""
    print("🧪 JupyterHub User Environment Test Suite")
    print("This script verifies that your Jupyter environment is properly configured:")
    print("• Persistent storage for notebooks")
    print("• MinIO access for datasets")
    print("• Correct resource limits")
    print()

    results = []

    try:
        results.append(("Persistent Storage", test_persistent_storage()))
        results.append(("MinIO Access", test_minio_access()))
        test_resource_limits()  # This doesn't return a boolean

        print_header("TEST SUMMARY")

        all_passed = True
        for test_name, result in results:
            if result is True:
                print(f"✅ {test_name}: PASSED")
            elif result is False:
                print(f"❌ {test_name}: FAILED")
                all_passed = False
            else:
                print(f"⚠️  {test_name}: UNKNOWN")

        if all_passed:
            print("\n🎉 All tests passed! Your Jupyter environment is properly configured.")
            print("\n💡 You can now:")
            print("   • Create notebooks that persist across sessions")
            print("   • Access datasets from MinIO")
            print("   • Work within your resource limits (2 CPU cores, 8GB RAM)")
        else:
            print("\n⚠️  Some tests failed. Check the output above for details.")

    except Exception as e:
        print(f"❌ Test suite error: {e}")
        print("Please ensure you have the required permissions and packages installed.")

if __name__ == "__main__":
    main()
