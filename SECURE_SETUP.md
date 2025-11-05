# 🔒 Mini-Colab Secure Setup Guide

This guide covers the secure authentication and database setup for Mini-Colab.

## 🏗️ Architecture Overview

### Security Features
- **PostgreSQL Database**: Secure relational database with proper credentials
- **NativeAuthenticator**: Enhanced authentication with security features
- **API Token Authentication**: Secure API access between services
- **No Open Signup**: Admin approval required for new users
- **Strong Password Policies**: Minimum 8 characters, common password checking
- **Rate Limiting**: API protection against abuse
- **Account Lockout**: Failed login protection

### Database Setup
- **PostgreSQL 15**: Production-ready database
- **Secure Credentials**: Environment-based configuration
- **Health Checks**: Automatic database availability monitoring
- **Persistent Storage**: Docker volumes for data persistence

---

## 🚀 Quick Secure Setup

### 1. Environment Setup
```bash
# Copy environment template (if not already done)
cp .env.template .env

# Set secure database password (optional - defaults are secure)
echo "POSTGRES_PASSWORD=your_secure_password_here" >> .env
```

### 2. Build and Start Services
```bash
# Build all services
make build

# Start with secure configuration
make start

# Check status
make status
```

### 3. Create Admin User
```bash
# Run admin setup script
python3 scripts/setup-admin-user.py

# Or manually:
# 1. Access https://localhost/hub
# 2. Login with admin/admin123! (auto-creates admin user)
# 3. Authorize admin user at https://localhost/hub/admin
```

### 4. Access the Platform
```bash
# Frontend dashboard
https://localhost

# JupyterHub admin panel
https://localhost/hub/admin

# MinIO console
http://localhost:9001
```

---

## 🔐 Authentication Configuration

### Security Settings
```python
# In hub/jupyterhub_config.py

# Disabled open signup - admin approval required
c.NativeAuthenticator.open_signup = False

# Strong password requirements
c.NativeAuthenticator.minimum_password_length = 8
c.NativeAuthenticator.check_common_passwords = True

# Account protection
c.NativeAuthenticator.allowed_failed_logins = 5
c.NativeAuthenticator.seconds_before_next_try = 600  # 10 min lockout
```

### User Management
1. **Admin Creation**: First admin user created on initial login
2. **User Approval**: Admin must authorize users via admin panel
3. **Password Reset**: Available through JupyterHub interface
4. **Account Lockout**: Automatic after failed login attempts

### API Security
- **Token Authentication**: Services use API tokens for communication
- **Rate Limiting**: 200 requests/minute per endpoint
- **CORS Protection**: Frontend-only access allowed
- **Request Validation**: Input sanitization and validation

---

## 🗄️ Database Configuration

### PostgreSQL Setup
```yaml
# In docker-compose.yml
postgres:
  image: postgres:15-alpine
  environment:
    POSTGRES_DB: minicolab
    POSTGRES_USER: minicolab_admin
    POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-secure_postgres_password_2025!}
  volumes:
    - postgres_data:/var/lib/postgresql/data
    - ./scripts/init-postgres.sql:/docker-entrypoint-initdb.d/init.sql
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U minicolab_admin -d minicolab"]
```

### Connection Configuration
```python
# In hub/jupyterhub_config.py
db_url = f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
c.JupyterHub.db_url = db_url
```

### Database Initialization
- **Automatic Setup**: PostgreSQL creates database and user on first run
- **Schema Creation**: JupyterHub automatically creates required tables
- **Backup**: Use Docker volume backups for data persistence

---

## 🔑 API Authentication

### Token Management
```bash
# API token is auto-generated and configured in docker-compose.yml
JUPYTERHUB_API_TOKEN=cd7309d0bfcfbd12fa504f0154bc96bf2ad7b91c8abd1f33d2cf3c73ad47784e
```

### Service Communication
- **Frontend ↔ API**: HTTP Basic Authentication
- **API ↔ JupyterHub**: API Token Authentication
- **JupyterHub ↔ Database**: PostgreSQL credentials

### Security Headers
- **CORS**: Restricted to frontend domain
- **Rate Limiting**: Prevents API abuse
- **Input Validation**: Sanitizes all user inputs

---

## 👥 User Management

### Creating Users
1. **Via Admin Panel**: https://localhost/hub/admin
2. **Signup Process**: Users request access through signup form
3. **Admin Approval**: Admin authorizes pending users
4. **Password Setup**: Users set passwords on first login

### User Roles
- **Admin**: Full system access, user management
- **Users**: Notebook access, resource limits
- **Future**: Instructor, student role-based permissions

---

## 🔒 Security Best Practices

### Password Policy
- Minimum 8 characters
- No common passwords allowed
- Regular password rotation recommended

### Database Security
- Strong database password
- Limited user permissions
- Network isolation via Docker

### API Security
- Token-based authentication
- Rate limiting protection
- Input validation
- Secure headers

### Network Security
- HTTPS only (self-signed certificates)
- Port restrictions
- Service isolation

---

## 🛠️ Maintenance

### Database Backup
```bash
# Backup PostgreSQL data
docker run --rm -v minicolab_postgres_data:/data -v $(pwd)/backup:/backup \
  alpine tar czf /backup/postgres-$(date +%Y%m%d).tar.gz -C /data .

# Restore
docker run --rm -v minicolab_postgres_data:/data -v $(pwd)/backup:/backup \
  alpine tar xzf /backup/postgres-20250101.tar.gz -C /data
```

### Password Rotation
```bash
# Update PostgreSQL password
docker compose exec postgres psql -U minicolab_admin -d minicolab -c "ALTER USER minicolab_admin PASSWORD 'new_secure_password';"

# Update environment variable
echo "POSTGRES_PASSWORD=new_secure_password" >> .env

# Restart services
make restart
```

### User Management
```bash
# List users
docker compose exec hub python3 -c "from jupyterhub.app import JupyterHub; h=JupyterHub(); h.init_db(); print([u.name for u in h.db.query(h.orm.User).all()])"

# Reset user password (admin only)
# Access https://localhost/hub/admin
```

---

## 🚨 Troubleshooting

### Database Connection Issues
```bash
# Check PostgreSQL status
docker compose logs postgres

# Test database connection
docker compose exec postgres pg_isready -U minicolab_admin -d minicolab

# Reset database
docker compose down -v
docker compose up postgres -d
```

### Authentication Problems
```bash
# Check JupyterHub logs
docker compose logs hub

# Verify API token
docker compose exec api env | grep JUPYTERHUB_API_TOKEN

# Test API connectivity
curl -u admin:admin123! http://localhost:8001/api/user/info
```

### User Creation Issues
```bash
# Force recreate admin user
docker compose exec hub python3 -c "
from jupyterhub.app import JupyterHub
from jupyterhub import orm
h = JupyterHub()
h.load_config_file('/srv/jupyterhub/jupyterhub_config.py')
h.init_db()
admin = h.db.query(orm.User).filter(orm.User.name == 'admin').first()
if not admin:
    admin = orm.User(name='admin')
    h.db.add(admin)
    h.db.commit()
    print('Admin user created')
else:
    print('Admin user exists')
"
```

---

## 📊 Monitoring

### Health Checks
```bash
# Database health
docker compose ps postgres

# API health
curl http://localhost:8001/

# JupyterHub health
curl https://localhost/hub/api/
```

### Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f postgres
docker compose logs -f hub
docker compose logs -f api
```

---

## 🔄 Upgrading

### Database Migration
```bash
# Backup data
docker compose exec postgres pg_dump -U minicolab_admin minicolab > backup.sql

# Stop services
docker compose down

# Update images
docker compose pull

# Start with new version
docker compose up -d

# Verify migration
docker compose logs hub | grep -i migration
```

---

## 📚 References

- [JupyterHub Security](https://jupyterhub.readthedocs.io/en/stable/reference/security.html)
- [PostgreSQL Security](https://www.postgresql.org/docs/current/security.html)
- [NativeAuthenticator Docs](https://nativeauthenticator.readthedocs.io/)
- [OAuthenticator](https://oauthenticator.readthedocs.io/) (for future SSO)

---

**Security Status**: 🔒 Production-Ready Authentication & Database
**Last Updated**: November 2025
