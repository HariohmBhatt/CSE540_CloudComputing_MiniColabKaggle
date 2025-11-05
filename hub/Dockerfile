FROM jupyterhub/jupyterhub:4.0

# Install DockerSpawner, NativeAuthenticator, Idle Culler, and PostgreSQL driver
RUN pip install --no-cache-dir \
    dockerspawner==12.1.0 \
    jupyterhub-nativeauthenticator==1.2.0 \
    oauthenticator==16.0.0 \
    jupyterhub-idle-culler==1.2.1 \
    psycopg2-binary==2.9.7

# Create working directory
WORKDIR /srv/jupyterhub

# Copy configuration
COPY jupyterhub_config.py /srv/jupyterhub/jupyterhub_config.py

# Create data directory
RUN mkdir -p /srv/jupyterhub/data

# Expose port
EXPOSE 8000

# Run JupyterHub
CMD ["jupyterhub", "-f", "/srv/jupyterhub/jupyterhub_config.py"]
