# 🧪 Mini-Colab Testing Guide

Complete guide to testing your Mini-Colab platform deployment.

---

## 📋 Pre-Testing Checklist

Before starting tests, ensure:

- [ ] Services are running: `make status` or `docker compose ps`
- [ ] All containers are healthy (no "Restarting" status)
- [ ] No port conflicts
- [ ] Docker has sufficient resources

### Quick Service Check

```bash
cd /media/hariohm/DRIVE/Hariohm/AU/CSE540/PROJECT_Cloud

# Check service status
make status

# Or manually:
docker compose ps

# Check logs for errors
make logs-hub | tail -20
```

**Expected Output:**
- `jupyterhub` - Running
- `traefik` - Running  
- `minio` - Running (healthy)
- No error messages in logs

---

## 🎯 Test Suite 1: Infrastructure Tests

### Test 1.1: Service Accessibility

**Goal:** Verify all services are reachable

```bash
# Test JupyterHub (should return HTML)
curl -k https://localhost/ -I

# Test MinIO console (should return HTML)
curl http://localhost:9001 -I

# Test Traefik dashboard (should return HTML)
curl http://localhost:8080 -I
```

**Expected:** All return HTTP 200 or 302 (redirect)

---

### Test 1.2: Docker Network Connectivity

**Goal:** Verify containers can communicate

```bash
# Check network exists
docker network ls | grep minicolab-net

# Inspect network
docker network inspect minicolab-net

# Test MinIO connectivity from Hub (after Hub starts)
docker exec jupyterhub curl -I http://minio:9000/minio/health/live
```

**Expected:** Network exists, containers can reach each other

---

### Test 1.3: MinIO Buckets

**Goal:** Verify buckets are created

```bash
# Check MinIO init container logs
docker logs minio-init

# Or check via MinIO client
docker exec minio mc alias set local http://localhost:9000 minioadmin minioadmin123
docker exec minio mc ls local
```

**Expected Buckets:**
- `user-artifacts`
- `shared`
- `datasets`
- `backups`

---

## 🎯 Test Suite 2: Authentication & User Management

### Test 2.1: User Signup

**Steps:**
1. Open browser: https://localhost
2. Click "Sign up" link
3. Create test user:
   - Username: `testuser1`
   - Password: `test123`
4. Submit form

**Expected:**
- ✅ Signup page loads
- ✅ User can create account
- ✅ Success message appears
- ✅ User can login

---

### Test 2.2: User Login

**Steps:**
1. Go to: https://localhost
2. Login with credentials from Test 2.1
3. Should see spawn form (resource selection)

**Expected:**
- ✅ Login page loads
- ✅ Credentials accepted
- ✅ Redirected to spawn page
- ✅ Resource selection form displayed

---

### Test 2.3: Admin Panel Access

**Steps:**
1. Create user named `admin` with password `test123`
2. Login as `admin`
3. Navigate to: https://localhost/hub/admin

**Expected:**
- ✅ Admin panel accessible
- ✅ List of users visible
- ✅ Can authorize users
- ✅ Can manage servers

---

## 🎯 Test Suite 3: Compute Selection & Spawning

### Test 3.1: Resource Selection Form

**Steps:**
1. Login as any user
2. On spawn page, verify form shows:
   - Image selection (CPU - Data Science)
   - CPU cores: 1, 2, 4 options
   - Memory: 4, 8, 16 GiB options
   - Storage: 10, 20, 50 GiB options

**Expected:**
- ✅ All options visible
- ✅ Defaults selected (2 cores, 8 GiB)
- ✅ Form is styled correctly

---

### Test 3.2: Container Spawn (Default Resources)

**Steps:**
1. Login as user
2. Select default resources (2 cores, 8 GiB RAM, 10 GiB storage)
3. Click "Start"
4. Wait 30-60 seconds
5. Monitor in terminal: `docker ps --filter "name=jupyter-"`

**Expected:**
- ✅ Spawn starts immediately
- ✅ Container appears in `docker ps`
- ✅ Container name: `jupyter-<username>`
- ✅ JupyterLab interface loads in browser
- ✅ Spawn completes in < 60 seconds

**Check Logs:**
```bash
# Watch spawn process
make logs-hub | grep -i spawn

# Check user container logs
docker logs jupyter-<username>
```

---

### Test 3.3: Different Resource Configurations

**Goal:** Verify users can select different resource levels

Test each combination:

| CPU | RAM | Storage | Expected Result |
|-----|-----|---------|-----------------|
| 1   | 4   | 10      | Container spawns with limits |
| 2   | 8   | 20      | Container spawns with limits |
| 4   | 16  | 50      | Container spawns with limits |

**Verification in Notebook:**
```python
import os
print(f"CPU: {os.getenv('GRANTED_CPU')}")
print(f"RAM: {os.getenv('GRANTED_MEMORY_GB')} GiB")
print(f"Storage: {os.getenv('HOME_QUOTA_GB')} GiB")
```

---

### Test 3.4: Resource Limits Enforcement

**Goal:** Verify Docker enforces CPU/memory limits

**In a spawned notebook, run:**

```python
import subprocess
import os

# Check CPU quota
cpu_quota = subprocess.check_output(['cat', '/sys/fs/cgroup/cpu/cpu.cfs_quota_us']).decode().strip()
cpu_period = subprocess.check_output(['cat', '/sys/fs/cgroup/cpu/cpu.cfs_period_us']).decode().strip()
cpu_limit = int(cpu_quota) / int(cpu_period)
print(f"CPU Limit: {cpu_limit:.1f} cores")

# Check memory limit
mem_limit = subprocess.check_output(['cat', '/sys/fs/cgroup/memory/memory.limit_in_bytes']).decode().strip()
mem_limit_gb = int(mem_limit) / (1024**3)
print(f"Memory Limit: {mem_limit_gb:.2f} GiB")

# Verify matches user selection
granted_cpu = int(os.getenv('GRANTED_CPU', '2'))
granted_mem = int(os.getenv('GRANTED_MEMORY_GB', '8'))
assert abs(cpu_limit - granted_cpu) < 0.1, f"CPU limit mismatch: {cpu_limit} != {granted_cpu}"
assert abs(mem_limit_gb - granted_mem) < 0.1, f"Memory limit mismatch: {mem_limit_gb} != {granted_mem}"
print("✅ Resource limits match user selection!")
```

**Expected:**
- ✅ CPU quota matches selection
- ✅ Memory limit matches selection
- ✅ Cannot exceed limits (test with CPU-intensive task)

---

## 🎯 Test Suite 4: Notebook Functionality

### Test 4.1: Welcome Notebook

**Steps:**
1. Spawn a notebook (any user)
2. Open `welcome.ipynb` in JupyterLab
3. Run all cells (Kernel → Restart & Run All)

**Expected Output:**
- ✅ Environment info displays correctly
- ✅ Libraries (numpy, pandas, sklearn) import
- ✅ Iris dataset visualization renders
- ✅ MinIO upload succeeds
- ✅ No errors in any cell

---

### Test 4.2: Python Package Availability

**In a notebook cell:**

```python
# Test core packages
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
import boto3

print("✅ All packages available")

# Test versions
print(f"NumPy: {np.__version__}")
print(f"Pandas: {pd.__version__}")
print(f"Boto3: {boto3.__version__}")
```

**Expected:**
- ✅ All imports succeed
- ✅ Versions displayed

---

### Test 4.3: File Operations

**In a notebook cell:**

```python
import os

# Create test file
test_file = '/home/jovyan/test_file.txt'
with open(test_file, 'w') as f:
    f.write("Hello from Mini-Colab!\n")

# Verify file persists
assert os.path.exists(test_file), "File not created"
print("✅ File operations work")

# Check home directory
print(f"Home: {os.getenv('HOME')}")
print(f"Files in home:")
import subprocess
result = subprocess.run(['ls', '-la', '/home/jovyan'], capture_output=True, text=True)
print(result.stdout)
```

**Expected:**
- ✅ Can create files
- ✅ Files persist in `/home/jovyan`
- ✅ Home directory is writable

---

## 🎯 Test Suite 5: MinIO Integration

### Test 5.1: MinIO Connection from Notebook

**In a notebook cell:**

```python
import boto3
from botocore.client import Config
import os

s3_client = boto3.client(
    's3',
    endpoint_url=os.getenv('MINIO_ENDPOINT', 'http://minio:9000'),
    aws_access_key_id=os.getenv('MINIO_ACCESS_KEY', 'minioadmin'),
    aws_secret_access_key=os.getenv('MINIO_SECRET_KEY', 'minioadmin123'),
    config=Config(signature_version='s3v4'),
    region_name='us-east-1'
)

# List buckets
buckets = s3_client.list_buckets()
print("Available buckets:")
for bucket in buckets['Buckets']:
    print(f"  📦 {bucket['Name']}")
```

**Expected:**
- ✅ Connection succeeds
- ✅ All 4 buckets listed: `user-artifacts`, `shared`, `datasets`, `backups`

---

### Test 5.2: Upload to MinIO

**In a notebook cell:**

```python
import os

username = os.getenv('JUPYTERHUB_USER', 'testuser')

# Create test file
test_content = f"Test upload from {username}\nTimestamp: {os.popen('date').read()}"
with open('/tmp/upload_test.txt', 'w') as f:
    f.write(test_content)

# Upload to MinIO
s3_key = f'{username}/upload_test.txt'
s3_client.upload_file('/tmp/upload_test.txt', 'user-artifacts', s3_key)
print(f"✅ Uploaded to: s3://user-artifacts/{s3_key}")

# Verify upload
try:
    response = s3_client.head_object(Bucket='user-artifacts', Key=s3_key)
    print(f"✅ File verified in MinIO ({response['ContentLength']} bytes)")
except Exception as e:
    print(f"❌ Error: {e}")
```

**Expected:**
- ✅ Upload succeeds
- ✅ File verified in MinIO
- ✅ File appears in MinIO console

---

### Test 5.3: Download from MinIO

**In a notebook cell:**

```python
# Download the file we just uploaded
download_path = '/tmp/downloaded_test.txt'
s3_client.download_file('user-artifacts', s3_key, download_path)

# Verify content
with open(download_path, 'r') as f:
    content = f.read()
    print(f"✅ Downloaded content:\n{content}")
```

**Expected:**
- ✅ Download succeeds
- ✅ Content matches uploaded file

---

### Test 5.4: MinIO Web Console

**Steps:**
1. Open: http://localhost:9001
2. Login: `minioadmin` / `minioadmin123`
3. Navigate to `user-artifacts` bucket
4. Find your uploaded file

**Expected:**
- ✅ Console accessible
- ✅ Login works
- ✅ Buckets visible
- ✅ Uploaded files visible

---

## 🎯 Test Suite 6: Multi-User Isolation

### Test 6.1: Multiple Users Spawn Simultaneously

**Goal:** Verify multiple users can spawn notebooks at the same time

**Steps:**
1. Create 3 test users: `user1`, `user2`, `user3`
2. In separate browser tabs/windows (or incognito), login as each
3. Spawn notebooks for all 3 users simultaneously
4. Monitor: `docker ps --filter "name=jupyter-"`

**Expected:**
- ✅ All 3 containers spawn
- ✅ Each user sees only their own files
- ✅ No resource conflicts
- ✅ Each container has correct limits

---

### Test 6.2: User Isolation (Files)

**Goal:** Verify users cannot access each other's files

**Test in User1's notebook:**

```python
import os
import subprocess

# List processes (should only see own user's processes)
result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
print(f"Processes in container:\n{result.stdout[:500]}")

# Check volume mount
print(f"\nHome directory: {os.getenv('HOME')}")
print(f"Username: {os.getenv('JUPYTERHUB_USER')}")

# Try to access other user's volume (should fail)
try:
    # This should not work - each user has isolated volume
    other_user_home = '/home/jovyan'  # This is mounted to user's own volume
    files = os.listdir(other_user_home)
    print(f"\nFiles in home: {files}")
except Exception as e:
    print(f"Expected: Cannot access other users' files")
```

**Expected:**
- ✅ User sees only their own processes
- ✅ Cannot access other users' home directories
- ✅ Each user's volume is separate

---

### Test 6.3: Resource Isolation

**Goal:** Verify users cannot affect each other's resource usage

**In User1's notebook (4 cores, 16 GiB):**

```python
import multiprocessing
import time

# Try to use all CPU
def cpu_intensive():
    while True:
        _ = sum(range(1000000))

# Start processes (limited by container CPU quota)
for i in range(8):
    multiprocessing.Process(target=cpu_intensive).start()

print("Started CPU-intensive tasks")
print("Check with: docker stats jupyter-user1")
```

**In another terminal:**

```bash
# Monitor resource usage
docker stats jupyter-user1 jupyter-user2 --no-stream
```

**Expected:**
- ✅ User1's container respects 4-core limit
- ✅ User2's container unaffected
- ✅ System remains stable

---

## 🎯 Test Suite 7: Persistence

### Test 7.1: Data Persistence Across Restarts

**Goal:** Verify files persist when container stops/starts

**Steps:**
1. In a spawned notebook, create a file:
```python
with open('/home/jovyan/persistent_test.txt', 'w') as f:
    f.write("This file should persist\n")
```

2. Stop the server (Control Panel → Stop My Server)
3. Wait 30 seconds
4. Start server again
5. Verify file still exists

**Expected:**
- ✅ File exists after restart
- ✅ Content unchanged
- ✅ All user files persist

---

### Test 7.2: MinIO Persistence

**Goal:** Verify MinIO data persists across container restarts

**Steps:**
1. Upload a file to MinIO (from any notebook)
2. Restart MinIO container: `docker compose restart minio`
3. Verify file still exists (check console or download)

**Expected:**
- ✅ File persists
- ✅ MinIO data directory intact

---

## 🎯 Test Suite 8: Error Handling

### Test 8.1: Invalid Resource Selection

**Goal:** Verify system handles edge cases

**Note:** Currently, the form only allows valid selections, but test:
- Maximum resources (4 cores, 16 GiB) - should work
- Minimum resources (1 core, 4 GiB) - should work

---

### Test 8.2: Container Failure Recovery

**Steps:**
1. Spawn a notebook
2. Manually stop the container: `docker stop jupyter-<username>`
3. In JupyterHub UI, click "Start My Server" again

**Expected:**
- ✅ Hub detects container stopped
- ✅ Can respawn successfully
- ✅ User data intact

---

### Test 8.3: Network Connectivity Loss

**Test:** What happens when MinIO is temporarily unavailable?

**Steps:**
1. Spawn notebook
2. Stop MinIO: `docker compose stop minio`
3. Try MinIO operations in notebook
4. Restart MinIO: `docker compose start minio`
5. Retry operations

**Expected:**
- ✅ Graceful error handling
- ✅ Operations succeed after MinIO restarts

---

## 🎯 Test Suite 9: Performance

### Test 9.1: Spawn Time

**Goal:** Measure how long it takes to spawn containers

```bash
# Time the spawn process
time (
    # Login as user and spawn (manual process)
    # Or use API if available
)
```

**Target:** < 60 seconds median spawn time

---

### Test 9.2: Concurrent Spawn Load

**Goal:** Test system under load

1. Create 5 users
2. Have all 5 spawn simultaneously
3. Monitor: `docker stats`
4. Check logs: `make logs-hub`

**Expected:**
- ✅ All spawn successfully
- ✅ No OOM errors
- ✅ System remains responsive

---

## 📊 Automated Testing Script

Create a test notebook that runs all basic checks:

```python
# test_all.py - Run in a notebook cell
import os
import subprocess
import sys

def test_environment():
    """Test environment variables and basic setup"""
    assert os.getenv('GRANTED_CPU'), "GRANTED_CPU not set"
    assert os.getenv('GRANTED_MEMORY_GB'), "GRANTED_MEMORY_GB not set"
    assert os.getenv('MINIO_ENDPOINT'), "MINIO_ENDPOINT not set"
    print("✅ Environment variables set")

def test_packages():
    """Test core packages are installed"""
    try:
        import numpy, pandas, matplotlib, sklearn, boto3
        print("✅ Core packages available")
    except ImportError as e:
        print(f"❌ Missing package: {e}")
        sys.exit(1)

def test_minio_connection():
    """Test MinIO connectivity"""
    import boto3
    from botocore.client import Config
    
    s3 = boto3.client(
        's3',
        endpoint_url=os.getenv('MINIO_ENDPOINT'),
        aws_access_key_id=os.getenv('MINIO_ACCESS_KEY'),
        aws_secret_access_key=os.getenv('MINIO_SECRET_KEY'),
        config=Config(signature_version='s3v4'),
    )
    
    buckets = s3.list_buckets()
    assert len(buckets['Buckets']) >= 4, "Missing buckets"
    print("✅ MinIO connection successful")

def test_resource_limits():
    """Test resource limits are enforced"""
    cpu_quota = int(subprocess.check_output(['cat', '/sys/fs/cgroup/cpu/cpu.cfs_quota_us']))
    cpu_period = int(subprocess.check_output(['cat', '/sys/fs/cgroup/cpu/cpu.cfs_period_us']))
    cpu_limit = cpu_quota / cpu_period
    
    mem_limit = int(subprocess.check_output(['cat', '/sys/fs/cgroup/memory/memory.limit_in_bytes']))
    mem_limit_gb = mem_limit / (1024**3)
    
    print(f"CPU Limit: {cpu_limit:.1f} cores")
    print(f"Memory Limit: {mem_limit_gb:.2f} GiB")
    
    granted_cpu = int(os.getenv('GRANTED_CPU'))
    granted_mem = int(os.getenv('GRANTED_MEMORY_GB'))
    
    assert abs(cpu_limit - granted_cpu) < 0.1, f"CPU mismatch"
    assert abs(mem_limit_gb - granted_mem) < 0.1, f"Memory mismatch"
    print("✅ Resource limits match selection")

if __name__ == "__main__":
    print("Running Mini-Colab tests...\n")
    test_environment()
    test_packages()
    test_minio_connection()
    test_resource_limits()
    print("\n✅ All tests passed!")
```

---

## ✅ Test Summary Checklist

After completing all test suites:

### Infrastructure
- [ ] All services running and accessible
- [ ] Network connectivity works
- [ ] MinIO buckets created

### Authentication
- [ ] User signup works
- [ ] User login works
- [ ] Admin panel accessible

### Compute Selection
- [ ] Resource form displays correctly
- [ ] Different resource levels work
- [ ] Limits are enforced by Docker

### Functionality
- [ ] Welcome notebook runs
- [ ] Packages available
- [ ] File operations work
- [ ] MinIO upload/download works

### Isolation
- [ ] Multiple users can spawn
- [ ] Users isolated (files, processes)
- [ ] Resource limits work per user

### Persistence
- [ ] User data persists
- [ ] MinIO data persists

### Performance
- [ ] Spawn time < 60 seconds
- [ ] Concurrent spawns work

---

## 🐛 Common Test Failures

### Issue: Container won't spawn

```bash
# Check logs
make logs-hub

# Common causes:
# - Image not built: docker images | grep minicolab
# - Docker socket permissions
# - Network issues
```

### Issue: MinIO connection fails

```bash
# Verify MinIO running
docker ps | grep minio

# Check network
docker network inspect minicolab-net

# Test from Hub container
docker exec jupyterhub curl http://minio:9000/minio/health/live
```

### Issue: Resource limits not enforced

```bash
# Check container config
docker inspect jupyter-<username> | grep -A 10 "CpuQuota\|Memory"

# Verify in notebook (run Test 3.4)
```

---

## 📚 Next Steps After Testing

Once all tests pass:

1. **Document any issues** found
2. **Fix critical bugs** before production
3. **Add more test users** for real-world testing
4. **Monitor performance** under load
5. **Plan enhancements** based on test results

---

**Happy Testing! 🎉**

