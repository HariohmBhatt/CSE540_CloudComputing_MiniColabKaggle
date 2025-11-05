#!/usr/bin/env python3
import json

notebook = {
    'cells': [
        {
            'cell_type': 'markdown',
            'metadata': {},
            'source': [
                '# Welcome to Mini-Colab! 🚀\n',
                '\n',
                'This is your personal Jupyter environment with persistent storage and MinIO access.\n',
                '\n',
                '## Your Environment:\n',
                '- **CPU**: 2 cores\n',
                '- **RAM**: 8 GB\n',
                '- **Storage**: 10 GB persistent home directory\n',
                '\n',
                '## Data Access:\n',
                '- **Home Directory**: `/home/jovyan/` (persistent)\n',
                '- **Datasets**: `/home/jovyan/datasets/` (from MinIO)\n',
                '- **Notebooks**: Save here for persistence\n',
                '\n',
                '## MinIO Access:\n',
                '```python\n',
                'import boto3\n',
                'import os\n',
                '\n',
                '# MinIO S3 client\n',
                's3_client = boto3.client(\n',
                '    "s3",\n',
                '    endpoint_url=os.environ.get("MINIO_ENDPOINT", "http://minio:9000"),\n',
                '    aws_access_key_id=os.environ.get("MINIO_ACCESS_KEY"),\n',
                '    aws_secret_access_key=os.environ.get("MINIO_SECRET_KEY"),\n',
                '    region_name="us-east-1",\n',
                '    use_ssl=False\n',
                ')\n',
                '\n',
                '# List buckets\n',
                'buckets = s3_client.list_buckets()\n',
                'print("Available buckets:", [b["Name"] for b in buckets["Buckets"]])\n',
                '```\n',
                '\n',
                '## Getting Started:\n',
                '1. Create a new notebook\n',
                '2. Access your datasets\n',
                '3. Save your work - it\'s persistent!\n'
            ]
        }
    ],
    'metadata': {
        'kernelspec': {
            'display_name': 'Python 3',
            'language': 'python',
            'name': 'python3'
        }
    },
    'nbformat': 4,
    'nbformat_minor': 4
}

with open('/home/jovyan/welcome.ipynb', 'w') as f:
    json.dump(notebook, f, indent=2)

print("Welcome notebook created!")
