# Docker Deployment Guide

Complete guide for deploying VSCode Remote SSH Manager using Docker.

## Quick Start

### 1. Web GUI (Production)

```bash
# Build and start the web GUI
docker-compose up -d web-gui

# Access at http://localhost:8000
```

### 2. Development Mode

```bash
# Start with hot reload
docker-compose --profile dev up dev

# Access at http://localhost:8000
```

### 3. CLI Operations

```bash
# Run CLI commands
docker-compose run --rm cli list-hosts
docker-compose run --rm cli test <hostname>
docker-compose run --rm cli deploy <hostname>
```

### 4. Run Tests

```bash
# Execute test suite
docker-compose --profile test up test

# View coverage report in ./coverage/htmlcov/index.html
```

---

## Docker Images

### Available Build Targets

| Target | Purpose | Size | Use Case |
|--------|---------|------|----------|
| `production` | Web GUI for production | ~150MB | Deployment |
| `development` | Dev with tools | ~200MB | Development |
| `cli` | CLI-only Alpine | ~50MB | Automation |
| `testing` | Test runner | ~200MB | CI/CD |

### Build Specific Target

```bash
# Production image
docker build --target production -t vscode-ssh-manager:prod .

# CLI image
docker build --target cli -t vscode-ssh-manager:cli .

# Development image
docker build --target development -t vscode-ssh-manager:dev .
```

---

## Configuration

### Environment Variables

```bash
# Set in docker-compose.yml or .env file
LOG_LEVEL=INFO          # Logging level (DEBUG, INFO, WARNING, ERROR)
WEB_PORT=8000           # Web GUI port
WEB_HOST=0.0.0.0        # Web GUI host
PYTHONUNBUFFERED=1      # Python output buffering
```

### Volume Mounts

```yaml
volumes:
  # SSH configuration (read-only recommended)
  - ~/.ssh:/home/appuser/.ssh:ro
  
  # Application config
  - ./config:/app/config
  
  # Logs (optional)
  - ./logs:/app/logs
```

**Security Note**: SSH keys are mounted read-only to prevent modification from container.

---

## Production Deployment

### With NGINX Reverse Proxy

1. **Create nginx.conf**:

```nginx
events {
    worker_connections 1024;
}

http {
    upstream vscode_ssh_manager {
        server web-gui:8000;
    }
    
    server {
        listen 80;
        server_name your-domain.com;
        
        # Redirect to HTTPS
        return 301 https://$server_name$request_uri;
    }
    
    server {
        listen 443 ssl http2;
        server_name your-domain.com;
        
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        
        location / {
            proxy_pass http://vscode_ssh_manager;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        
        # WebSocket support
        location /ws {
            proxy_pass http://vscode_ssh_manager;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

2. **Start with NGINX**:

```bash
# Place SSL certificates in ./ssl/
docker-compose --profile production up -d web-gui nginx
```

### Health Checks

```bash
# Check service health
docker-compose ps

# View logs
docker-compose logs -f web-gui

# Manual health check
curl http://localhost:8000/api/health
```

---

## Development Workflow

### Hot Reload Development

```bash
# Start dev server
docker-compose --profile dev up dev

# Make changes to src/ - auto-reloads
# View logs
docker-compose logs -f dev
```

### Running Tests in Container

```bash
# Full test suite
docker-compose --profile test up test

# Specific tests
docker-compose run --rm test pytest tests/test_web_gui_api.py -v

# With coverage
docker-compose run --rm test pytest tests/ --cov=src --cov-report=html
```

### Debugging

```bash
# Access container shell
docker-compose exec web-gui /bin/bash

# Check Python environment
docker-compose exec web-gui python --version
docker-compose exec web-gui pip list

# View application logs
docker-compose exec web-gui tail -f /app/logs/app.log
```

---

## CLI Usage in Docker

### Common Commands

```bash
# List all hosts
docker-compose run --rm cli list-hosts

# Test connection
docker-compose run --rm cli test production-server

# Deploy server
docker-compose run --rm cli deploy production-server

# Verify server
docker-compose run --rm cli verify production-server

# Setup workspace
docker-compose run --rm cli setup-workspace production-server

# Update settings
docker-compose run --rm cli update-settings production-server

# Show help
docker-compose run --rm cli --help
```

### Batch Operations

```bash
# Test all hosts
docker-compose run --rm cli test-all

# Deploy to multiple hosts
docker-compose run --rm cli deploy host1 host2 host3
```

---

## Troubleshooting

### Common Issues

#### 1. Permission Denied on .ssh

```bash
# Check permissions
ls -la ~/.ssh

# Fix permissions
chmod 700 ~/.ssh
chmod 600 ~/.ssh/id_*
chmod 644 ~/.ssh/*.pub
```

#### 2. Container Can't Access SSH Keys

```bash
# Verify mount
docker-compose exec web-gui ls -la /home/appuser/.ssh

# Check ownership
docker-compose exec web-gui whoami
```

#### 3. Web GUI Not Accessible

```bash
# Check if running
docker-compose ps web-gui

# Check logs
docker-compose logs web-gui

# Verify port binding
docker ps | grep 8000
```

#### 4. Database/Config Not Persisting

```bash
# Check volume mounts
docker volume ls
docker volume inspect vscode-ssh-manager_config-data

# Verify config mount
docker-compose exec web-gui ls -la /app/config
```

### Reset Everything

```bash
# Stop and remove containers
docker-compose down

# Remove images
docker-compose down --rmi all

# Remove volumes (WARNING: deletes data)
docker-compose down -v

# Rebuild fresh
docker-compose build --no-cache
docker-compose up -d
```

---

## Performance Optimization

### Multi-Stage Build

The Dockerfile uses multi-stage builds for optimization:

```bash
# Build production (smallest)
docker build --target production -t vscode-ssh-manager:prod .

# Build CLI (Alpine-based, smallest)
docker build --target cli -t vscode-ssh-manager:cli .
```

### Layer Caching

```bash
# Use BuildKit for better caching
DOCKER_BUILDKIT=1 docker build -t vscode-ssh-manager .

# With docker-compose
COMPOSE_DOCKER_CLI_BUILD=1 DOCKER_BUILDKIT=1 docker-compose build
```

### Resource Limits

```yaml
# In docker-compose.yml
services:
  web-gui:
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

---

## Security Best Practices

1. **SSH Keys**: Always mount as read-only (`:ro`)
2. **Non-Root User**: Images run as `appuser` (UID 1000)
3. **No Secrets in Images**: Use environment variables or Docker secrets
4. **Network Isolation**: Use Docker networks
5. **Health Checks**: Monitor container health
6. **SSL/TLS**: Use NGINX with proper certificates in production
7. **Update Regularly**: Rebuild images for security patches

---

## CI/CD Integration

### GitHub Actions

```yaml
- name: Build Docker Image
  run: docker build --target production -t vscode-ssh-manager:${{ github.sha }} .

- name: Run Tests
  run: docker-compose --profile test up --exit-code-from test

- name: Push to Registry
  run: |
    docker tag vscode-ssh-manager:${{ github.sha }} registry/vscode-ssh-manager:latest
    docker push registry/vscode-ssh-manager:latest
```

### GitLab CI

```yaml
build:
  stage: build
  script:
    - docker build --target production -t vscode-ssh-manager .
    
test:
  stage: test
  script:
    - docker-compose --profile test up --exit-code-from test
```

---

## Advanced Usage

### Custom Configuration

```bash
# Use custom config file
docker-compose run --rm -v ./custom-config.yaml:/app/config/default.yaml cli list-hosts
```

### Multiple Environments

```bash
# Create environment-specific compose files
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Or use .env files
docker-compose --env-file .env.production up -d
```

### Scaling

```bash
# Run multiple web instances
docker-compose up -d --scale web-gui=3

# Use load balancer
# Add nginx or traefik configuration
```

---

## Monitoring

### Container Stats

```bash
# Real-time stats
docker stats vscode-ssh-manager-web

# Logs
docker-compose logs -f --tail=100 web-gui
```

### Application Metrics

```bash
# Health endpoint
curl http://localhost:8000/api/health

# Version info
curl http://localhost:8000/api/version
```

---

## Migration from Local Install

```bash
# 1. Export current config
cp ~/.vscode-ssh-manager/config.yaml ./config/

# 2. Start Docker version
docker-compose up -d web-gui

# 3. Verify hosts
docker-compose exec web-gui python vscode-ssh-manager --cli list-hosts

# 4. Test connections
docker-compose exec web-gui python vscode-ssh-manager --cli test-all
```

---

## Support

For issues or questions:

- GitHub Issues: [Project Issues](https://github.com/yourusername/vscode-ssh-manager/issues)
- Documentation: [Full Docs](../docs/)
- Docker Hub: [Image Repository](https://hub.docker.com/r/yourusername/vscode-ssh-manager)

---

**Last Updated**: November 26, 2025  
**Version**: 2.1.0  
**Docker Version**: 24.0+  
**Docker Compose Version**: 2.0+
