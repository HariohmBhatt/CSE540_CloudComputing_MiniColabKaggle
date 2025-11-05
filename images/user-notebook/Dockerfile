# Custom Jupyter Notebook Image with MinIO Access
FROM jupyter/datascience-notebook:python-3.11

# Install MinIO client and additional packages for data access
USER root

# Install MinIO client (mc)
RUN wget -O /usr/local/bin/mc https://dl.min.io/client/mc/release/linux-amd64/mc && \
    chmod +x /usr/local/bin/mc

# Install boto3 for Python MinIO access
RUN pip install --no-cache-dir boto3 minio

# Install additional packages for data science workflows
RUN pip install --no-cache-dir \
    pandas \
    numpy \
    matplotlib \
    seaborn \
    scikit-learn \
    jupyterlab-git \
    jupyterlab-github

# Create datasets directory structure
RUN mkdir -p /home/jovyan/datasets /home/jovyan/work /home/jovyan/notebooks

# Create initialization script for MinIO access
RUN echo '#!/bin/bash\n\
echo "🔗 Setting up MinIO access..."\n\
\n\
# Configure MinIO client if environment variables are set\n\
if [ -n "$MINIO_ENDPOINT" ] && [ -n "$MINIO_ACCESS_KEY" ] && [ -n "$MINIO_SECRET_KEY" ]; then\n\
    echo "Configuring MinIO client..."\n\
    mc alias set myminio "$MINIO_ENDPOINT" "$MINIO_ACCESS_KEY" "$MINIO_SECRET_KEY" --api S3v4\n\
    \n\
    # Create local datasets directory if it doesn'\''t exist\n\
    mkdir -p /home/jovyan/datasets\n\
    \n\
    # Try to sync datasets from MinIO (if bucket exists)\n\
    echo "Attempting to sync datasets from MinIO..."\n\
    mc mirror myminio/datasets /home/jovyan/datasets/ --overwrite || echo "Could not sync datasets (bucket may not exist yet)"\n\
    \n\
    echo "MinIO setup complete. You can access datasets at /home/jovyan/datasets/"\n\
else\n\
    echo "MinIO environment variables not set. Skipping MinIO setup."\n\
fi\n\
' > /usr/local/bin/setup-minio.sh && chmod +x /usr/local/bin/setup-minio.sh

# Copy and run welcome notebook creator
COPY create_welcome.py /tmp/create_welcome.py
RUN python3 /tmp/create_welcome.py && rm /tmp/create_welcome.py

# Switch back to jovyan user
USER jovyan

# Set working directory
WORKDIR /home/jovyan

# Run MinIO setup on container start
CMD ["/bin/bash", "-c", "/usr/local/bin/setup-minio.sh && start-notebook.sh --notebook-dir=/home/jovyan"]
