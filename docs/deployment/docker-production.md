# Production Docker Guide

This document explains Docker deployment for production.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** DevOps, Developers
**Related Documents:** [Server Deployment](server.md), [Cloud Deployment](cloud.md)

---

## Table of Contents

1. [Docker Setup](#docker-setup)
2. [Docker Compose](#docker-compose)
3. [Production Settings](#production-settings)
4. [Scaling](#scaling)

---

## Docker Setup

### Build Image

```bash
# Build ALP image
docker build -t alp:latest .
```

### Run Container

```bash
# Run ALP
docker run -d \
  --name alp \
  -p 8000:8000 \
  -v alp_data:/data \
  -e ALP_API_KEY=your-key \
  -e ALP_SECRET_KEY=your-secret \
  alp:latest
```

### Volume Mounts

| Host Path | Container Path | Purpose |
|-----------|----------------|---------|
| alp_data | /data | Database storage |
| ./config.yaml | /app/config.yaml | Configuration |
| ./logs | /app/logs | Logs |

---

## Docker Compose

### Basic Setup

**docker-compose.yml:**

```yaml
version: '3.8'

services:
  alp:
    image: alp:latest
    ports:
      - "8000:8000"
    volumes:
      - alp_data:/data
      - ./config.yaml:/app/config.yaml:ro
      - ./logs:/app/logs
    environment:
      - ALP_API_KEY=${ALP_API_KEY}
      - ALP_SECRET_KEY=${ALP_SECRET_KEY}
      - ALP_DATA_PATH=/data
    restart: unless-stopped

volumes:
  alp_data:
```

### Production Setup

**docker-compose.prod.yml:**

```yaml
version: '3.8'

services:
  alp:
    image: alp:latest
    ports:
      - "8000:8000"
    volumes:
      - alp_data:/data
      - ./config.yaml:/app/config.yaml:ro
      - ./logs:/app/logs
    environment:
      - ALP_API_KEY=${ALP_API_KEY}
      - ALP_SECRET_KEY=${ALP_SECRET_KEY}
      - ALP_DATA_PATH=/data
      - ALP_LOG_LEVEL=INFO
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          memory: 4G
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  alp_data:
```

### Run Production

```bash
# Build
docker compose -f docker-compose.prod.yml build

# Run
docker compose -f docker-compose.prod.yml up -d

# View logs
docker compose -f docker-compose.prod.yml logs -f

# Stop
docker compose -f docker-compose.prod.yml down
```

---

## Production Settings

### Resource Limits

```yaml
deploy:
  resources:
    limits:
      cpus: '4'
      memory: 8G
    reservations:
      memory: 4G
```

### Health Checks

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 60s
```

### Logging

```yaml
logging:
  driver: json-file
  options:
    max-size: 100m
    max-file: '3'
```

---

## Scaling

### Multiple Containers

```yaml
services:
  alp:
    image: alp:latest
    deploy:
      replicas: 3
```

### Load Balancing

Use nginx for load balancing:

```nginx
upstream alp_servers {
    server alp_1:8000;
    server alp_2:8000;
    server alp_3:8000;
}

server {
    location / {
        proxy_pass http://alp_servers;
    }
}
```

---

## Related Documents

- [Server Deployment](server.md) - Linux server deployment
- [Cloud Deployment](cloud.md) - Cloud deployment
- [Security](security.md) - Security configuration
