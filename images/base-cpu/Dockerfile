# Mini-Colab Base CPU Notebook Image
# Based on Jupyter Docker Stacks

FROM jupyter/scipy-notebook:python-3.11

# Switch to root for installations
USER root

# Install additional system packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    vim \
    curl \
    git \
    htop \
    && rm -rf /var/lib/apt/lists/*

# Switch back to jovyan user
USER ${NB_UID}

# Install additional Python packages
RUN pip install --no-cache-dir \
    boto3==1.28.* \
    s3fs==2023.* \
    seaborn==0.13.* \
    plotly==5.17.* \
    scikit-image==0.22.* \
    xgboost==2.0.* \
    lightgbm==4.1.* \
    openpyxl==3.1.* \
    sqlalchemy==2.0.* \
    psycopg2-binary==2.9.* \
    requests==2.31.*

# Install JupyterLab extensions
RUN pip install --no-cache-dir \
    jupyterlab-git==0.50.* \
    jupyterlab-lsp==5.0.* \
    python-lsp-server[all]==1.9.*

# Create directories for datasets and artifacts
RUN mkdir -p /home/jovyan/datasets /home/jovyan/artifacts

# Add welcome notebook
COPY --chown=${NB_UID}:${NB_GID} welcome.ipynb /home/jovyan/welcome.ipynb

# Labels
LABEL maintainer="Mini-Colab Team"
LABEL description="Base CPU data science environment with Python 3.11"
LABEL version="0.1.0"

# Default command (inherited from base image)
# Starts JupyterLab
