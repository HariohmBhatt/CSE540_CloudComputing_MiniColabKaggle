# Mini-Colab Setup Guide

## 🎯 Overview
Your JupyterHub deployment is now configured with:
- **Persistent Storage**: 10GB home directory per user
- **Resource Limits**: 2 CPU cores, 8GB RAM per user
- **MinIO Integration**: Access to datasets bucket
- **Custom Environment**: Enhanced data science tools
- **User Dashboard**: Modern React frontend for notebook management

## 📦 Prerequisites Setup

### Node.js and npm Installation

The frontend dashboard requires Node.js and npm for building the React application. Install them on your host system:

```bash
# Update package list
sudo apt update

# Install Node.js and npm (Ubuntu/Debian)
sudo apt install -y nodejs npm

# Verify installation
node --version
npm --version
```

### Generate Frontend Dependencies

Before building the Docker images, you need to generate the package-lock.json file for reproducible builds:

**Option 1: Use the setup script (recommended)**
```bash
./scripts/setup-frontend.sh
```

**Option 2: Manual setup**
```bash
# Navigate to the frontend directory
cd frontend/web

# Install dependencies and generate package-lock.json
npm install

# This creates package-lock.json which is needed for 'npm ci' in Docker builds
```

**Note**: The setup script checks for npm installation and provides helpful error messages. Run this step before building Docker images.

## 🚀 User Experience

### When Users Log In:
1. **Custom Notebook Image**: Users get a feature-rich environment with MinIO client, boto3, and enhanced packages
2. **Persistent Storage**: All notebooks and files are saved to `/home/jovyan/` (persistent Docker volume)
3. **MinIO Access**: Automatic setup of MinIO client with dataset access
4. **Welcome Notebook**: Interactive guide with usage examples

### Directory Structure:
```
/home/jovyan/
├── welcome.ipynb          # Welcome and usage guide
├── datasets/              # MinIO datasets (auto-synced)
├── work/                  # Working directory
├── notebooks/             # Additional notebooks folder
└── [user files]          # All user-created files persist
```

## 🔧 Configuration Details

### Resource Limits (Per User):
- **CPU**: 2 cores (enforced via Docker CPU quota)
- **RAM**: 8GB (enforced via Docker memory limit)
- **Storage**: 10GB persistent home directory

### Environment Variables:
```bash
GRANTED_CPU=2
GRANTED_MEMORY_GB=8
HOME_QUOTA_GB=10
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123
```

## 📊 Testing Your Setup

### 1. Spawn a User Session
Log in as "demo" user → spawn notebook → verify resources

### 2. Run Resource Verification
In a Jupyter cell, run the verification script:
```python
# Copy and paste the verification code from verify_resources.py
```

### 3. Test MinIO Access
```python
import boto3
import os

# MinIO S3 client
s3_client = boto3.client(
    's3',
    endpoint_url=os.environ.get('MINIO_ENDPOINT'),
    aws_access_key_id=os.environ.get('MINIO_ACCESS_KEY'),
    aws_secret_access_key=os.environ.get('MINIO_SECRET_KEY'),
    region_name='us-east-1',
    use_ssl=False
)

# List buckets
buckets = s3_client.list_buckets()
print("Available buckets:", [b['Name'] for b in buckets['Buckets']])

# List datasets
try:
    objects = s3_client.list_objects_v2(Bucket='datasets')
    if 'Contents' in objects:
        print("Datasets available:")
        for obj in objects['Contents']:
            print(f"  - {obj['Key']} ({obj['Size']} bytes)")
except Exception as e:
    print(f"No datasets found: {e}")
```

### 4. Test Persistence
1. Create a notebook with some content
2. Log out and log back in
3. Verify the notebook still exists

## 🛠️ Management Commands

### Build Custom Image:
```bash
./scripts/build-user-image.sh
```

### Build Frontend Dashboard:
```bash
# Setup frontend dependencies (one-time setup)
./scripts/setup-frontend.sh

# Build frontend Docker images
make build-frontend

# Or build individually
docker compose build api frontend
```

### Check User Resources:
```bash
./scripts/test-resources.sh <username>
```

### Monitor System:
```bash
docker stats                    # Real-time container stats
docker inspect jupyter-<user>   # Detailed container info
```

### Access MinIO:
- **Web UI**: http://localhost:9001
- **Credentials**: minioadmin / minioadmin123
- **API**: http://localhost:9000

## 🎉 Success Checklist

✅ **Container starts successfully** (no exit code 2 errors)  
✅ **Resource limits applied** (2 CPU, 8GB RAM, 10GB storage)  
✅ **Notebooks save persistently** (survive container restarts)  
✅ **MinIO access works** (datasets bucket accessible)  
✅ **Environment variables set** (GRANTED_* variables available)  
✅ **Frontend dashboard accessible** (https://localhost)  
✅ **User authentication works** (login/logout functional)  
✅ **Notebook management works** (start/stop/open notebooks)  

## 🔍 Troubleshooting

### If containers fail to start:
```bash
docker logs jupyter-<username>
docker inspect jupyter-<username>
```

### If resources aren't applied:
```bash
./scripts/test-resources.sh <username>
```

### If MinIO access fails:
```bash
# Check MinIO is running
docker logs minio

# Check bucket exists
docker run --rm --network minicolab-net minio/mc:latest ls myminio/
```

### If frontend build fails:
```bash
# Check if npm is installed
npm --version

# If npm ci fails with package-lock.json error:
cd frontend/web
npm install  # This generates package-lock.json
cd ../..

# Then retry the build
make build-frontend

# Check frontend container logs
docker compose logs frontend
docker compose logs api
```

### If dashboard login fails:
```bash
# Check API service is running
docker compose ps api

# Check API logs for authentication errors
docker compose logs api

# Verify JupyterHub is accessible
curl -k https://localhost/hub/api/status
```

## 📈 Scaling & Production

For production deployment:
- Increase resource limits as needed
- Add user authentication (LDAP, OAuth)
- Configure persistent volumes on shared storage
- Set up monitoring and logging
- Configure backup strategies

---

**Your Mini-Colab environment is now fully configured! 🚀**
