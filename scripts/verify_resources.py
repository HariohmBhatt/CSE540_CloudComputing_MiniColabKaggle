#!/usr/bin/env python3
"""
Resource Verification Script for JupyterHub Containers
This script verifies that the container has the expected resource limits:
- CPU: 2 cores
- RAM: 8 GB
- Storage: 10 GB home directory (advisory)
"""

import os
import psutil
import shutil
import platform
import subprocess
from pathlib import Path

def print_header(title):
    print(f"\n{'='*60}")
    print(f"🔍 {title}")
    print('='*60)

def check_cpu_resources():
    """Check CPU cores and limits"""
    print_header("CPU RESOURCE VERIFICATION")

    # Get logical CPU count
    logical_cpus = psutil.cpu_count(logical=True)
    physical_cpus = psutil.cpu_count(logical=False)

    print(f"📊 Logical CPU cores: {logical_cpus}")
    print(f"📊 Physical CPU cores: {physical_cpus}")

    # Try to get CPU quota information (Linux cgroups)
    try:
        # Try cgroup v2 first (unified hierarchy)
        cpu_max_path = "/sys/fs/cgroup/cpu.max"
        if os.path.exists(cpu_max_path):
            with open(cpu_max_path, 'r') as f:
                cpu_max_content = f.read().strip()
                if cpu_max_content != "max":
                    parts = cpu_max_content.split()
                    if len(parts) == 2:
                        cpu_quota = int(parts[0])
                        cpu_period = int(parts[1])
                        if cpu_quota > 0 and cpu_period > 0:
                            allocated_cores = cpu_quota / cpu_period
                            print(f"🎯 Docker CPU limit (cgroup v2): {allocated_cores:.1f} cores")
                            if abs(allocated_cores - 2.0) < 0.1:
                                print("✅ PASS: CPU limit correctly set to 2 cores")
                            else:
                                print(f"❌ FAIL: Expected 2 cores, got {allocated_cores:.1f}")
                        else:
                            print("ℹ️  No CPU limits detected (unlimited)")
                    else:
                        print("ℹ️  Could not parse CPU max format")
                else:
                    print("ℹ️  CPU limits set to maximum (unlimited)")
        else:
            # Try cgroup v1
            cpu_quota_path = "/sys/fs/cgroup/cpu/cpu.cfs_quota_us"
            cpu_period_path = "/sys/fs/cgroup/cpu/cpu.cfs_period_us"

            if os.path.exists(cpu_quota_path) and os.path.exists(cpu_period_path):
                with open(cpu_quota_path, 'r') as f:
                    cpu_quota = int(f.read().strip())
                with open(cpu_period_path, 'r') as f:
                    cpu_period = int(f.read().strip())

                if cpu_quota > 0 and cpu_period > 0:
                    allocated_cores = cpu_quota / cpu_period
                    print(f"🎯 Docker CPU limit (cgroup v1): {allocated_cores:.1f} cores")
                    if abs(allocated_cores - 2.0) < 0.1:
                        print("✅ PASS: CPU limit correctly set to 2 cores")
                    else:
                        print(f"❌ FAIL: Expected 2 cores, got {allocated_cores:.1f}")
                else:
                    print("ℹ️  No CPU limits detected (unlimited)")
            else:
                print("ℹ️  CPU cgroup information not available")

    except Exception as e:
        print(f"⚠️  Could not read CPU limits: {e}")

    # Check environment variable
    granted_cpu = os.environ.get('GRANTED_CPU')
    if granted_cpu:
        print(f"🏷️  Environment variable GRANTED_CPU: {granted_cpu}")
        if granted_cpu == '2':
            print("✅ PASS: Environment variable matches expected value")
        else:
            print(f"❌ FAIL: Expected GRANTED_CPU=2, got {granted_cpu}")
    else:
        print("⚠️  GRANTED_CPU environment variable not set")

def check_memory_resources():
    """Check memory limits"""
    print_header("MEMORY RESOURCE VERIFICATION")

    # Get system memory info
    mem = psutil.virtual_memory()
    print(".1f")
    print(".1f")
    print(".1f")

    # Try to get memory limits from cgroups
    try:
        # Try cgroup v2 first (unified hierarchy)
        mem_max_path = "/sys/fs/cgroup/memory.max"
        if os.path.exists(mem_max_path):
            with open(mem_max_path, 'r') as f:
                mem_max_content = f.read().strip()
                if mem_max_content != "max":
                    mem_limit_bytes = int(mem_max_content)

                    # Convert to GB
                    mem_limit_gb = mem_limit_bytes / (1024**3)

                    print(f"🎯 Docker memory limit (cgroup v2): {mem_limit_gb:.1f} GB")
                    if abs(mem_limit_gb - 8.0) < 0.1:
                        print("✅ PASS: Memory limit correctly set to 8 GB")
                    else:
                        print(f"❌ FAIL: Expected 8 GB, got {mem_limit_gb:.1f} GB")
                else:
                    print("ℹ️  Memory limits set to maximum (unlimited)")
        else:
            # Try cgroup v1
            mem_limit_path = "/sys/fs/cgroup/memory/memory.limit_in_bytes"
            if os.path.exists(mem_limit_path):
                with open(mem_limit_path, 'r') as f:
                    mem_limit_bytes = int(f.read().strip())

                # Convert to GB
                mem_limit_gb = mem_limit_bytes / (1024**3)

                print(f"🎯 Docker memory limit (cgroup v1): {mem_limit_gb:.1f} GB")
                if abs(mem_limit_gb - 8.0) < 0.1:
                    print("✅ PASS: Memory limit correctly set to 8 GB")
                else:
                    print(f"❌ FAIL: Expected 8 GB, got {mem_limit_gb:.1f} GB")
            else:
                print("ℹ️  Memory cgroup information not available")

    except Exception as e:
        print(f"⚠️  Could not read memory limits: {e}")

    # Check environment variable
    granted_mem = os.environ.get('GRANTED_MEMORY_GB')
    if granted_mem:
        print(f"🏷️  Environment variable GRANTED_MEMORY_GB: {granted_mem}")
        if granted_mem == '8':
            print("✅ PASS: Environment variable matches expected value")
        else:
            print(f"❌ FAIL: Expected GRANTED_MEMORY_GB=8, got {granted_mem}")
    else:
        print("⚠️  GRANTED_MEMORY_GB environment variable not set")

def check_storage_resources():
    """Check storage/disk space"""
    print_header("STORAGE RESOURCE VERIFICATION")

    # Check home directory disk usage
    home_dir = Path.home()
    stat = shutil.disk_usage(home_dir)

    total_gb = stat.total / (1024**3)
    used_gb = stat.used / (1024**3)
    free_gb = stat.free / (1024**3)

    print(f"🏠 Home directory: {home_dir}")
    print(".1f")
    print(".1f")
    print(".1f")

    # Check if we're in a Docker container by looking for .dockerenv
    if os.path.exists('/.dockerenv'):
        print("🐳 Running in Docker container")

        # Try to get mount information
        try:
            result = subprocess.run(['df', '-h', str(home_dir)],
                                  capture_output=True, text=True, check=True)
            print("📊 Disk usage details:")
            print(result.stdout)
        except subprocess.CalledProcessError as e:
            print(f"⚠️  Could not get disk usage: {e}")
    else:
        print("ℹ️  Not running in Docker container")

    # Check environment variable (advisory limit)
    home_quota = os.environ.get('HOME_QUOTA_GB')
    if home_quota:
        print(f"🏷️  Environment variable HOME_QUOTA_GB: {home_quota} GB (advisory)")
        if home_quota == '10':
            print("✅ PASS: Environment variable matches expected value")
        else:
            print(f"❌ FAIL: Expected HOME_QUOTA_GB=10, got {home_quota}")
    else:
        print("⚠️  HOME_QUOTA_GB environment variable not set")

def check_system_info():
    """Display system information"""
    print_header("SYSTEM INFORMATION")

    print(f"🖥️  Platform: {platform.platform()}")
    print(f"🐧 Kernel: {platform.release()}")
    print(f"🏗️  Architecture: {platform.machine()}")

    # Check if running in container
    if os.path.exists('/.dockerenv'):
        print("🐳 Containerized: Yes (Docker)")

        # Try to get container info
        try:
            with open('/proc/1/cgroup', 'r') as f:
                cgroup_info = f.read().strip()
                # Extract container ID from cgroup
                container_id = None
                for line in cgroup_info.split('\n'):
                    if 'docker' in line:
                        parts = line.split('/')
                        if len(parts) > 3:
                            container_id = parts[-1][:12]  # First 12 chars
                            break
                if container_id:
                    print(f"🆔 Container ID: {container_id}")
        except Exception as e:
            print(f"⚠️  Could not get container ID: {e}")
    else:
        print("🐳 Containerized: No")

    print(f"👤 User: {os.environ.get('USER', 'unknown')}")
    print(f"🏠 Home: {os.environ.get('HOME', 'unknown')}")

def main():
    """Main verification function"""
    print("🚀 JupyterHub Resource Verification Script")
    print("This script verifies your container has the expected resource limits:")
    print("• CPU: 2 cores")
    print("• RAM: 8 GB")
    print("• Storage: 10 GB home directory (advisory)")
    print()

    try:
        check_system_info()
        check_cpu_resources()
        check_memory_resources()
        check_storage_resources()

        print_header("VERIFICATION COMPLETE")
        print("🎯 Review the results above to confirm your resource limits are working correctly.")
        print("\n💡 Tips:")
        print("• All values should match your JupyterHub spawn form selections")
        print("• CPU and Memory limits are enforced by Docker")
        print("• Storage limits are advisory (environment variables)")
        print("• Use 'docker stats' from host to monitor real-time usage")

    except Exception as e:
        print(f"❌ Script error: {e}")
        print("Please ensure you have the required permissions and packages installed.")

if __name__ == "__main__":
    main()
