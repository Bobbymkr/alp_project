# ALP Project - Deployment Guide

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Platform Teams  
**Project Version:** 4.0.0

---

## Overview

This guide covers deployment options for ALP from development to production, including Docker, Kubernetes, and cloud deployment strategies.

---

## Quick Deployment Options

### Option 1: Local Development

```bash
# Clone and setup
git clone https://github.com/Bobbymkr/alp.git
cd alp
pip install -e .

# Run
python main.py
```

### Option 2: Docker (Recommended)

```bash
# Clone
git clone https://github.com/Bobbymkr/alp.git
cd alp

# Configure
cp .env.example .env
# Edit .env with your settings

# Deploy
docker-compose up -d
```

### Option 3: Production Docker

```bash
# Build production image
docker build -t alp:latest .

# Run with production settings
docker-compose -f docker-compose.prod.yml up -d
```

---

## Docker Deployment

### Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 app

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# Copy application
COPY --chown=app:app . .

# Switch to non-root user
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose (Development)

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./config.yaml:/app/config.yaml:ro
    environment:
      - ALP_API_KEY=${ALP_API_KEY}
      - LOG_LEVEL=INFO
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped
```

### Docker Compose (Production)

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  api:
    image: alp:latest
    ports:
      - "8000:8000"
    volumes:
      - data_volume:/app/data
      - logs_volume:/app/logs
      - ./config.prod.yaml:/app/config.yaml:ro
    environment:
      - ALP_API_KEY=${ALP_API_KEY}
      - LOG_LEVEL=WARNING
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: always
    deploy:
      resources:
        limits:
          memory: 16G
        reservations:
          memory: 8G
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - api
    restart: always

volumes:
  data_volume:
  logs_volume:
```

---

## Kubernetes Deployment

### Namespace

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: alp
```

### ConfigMap

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: alp-config
  namespace: alp
data:
  LOG_LEVEL: "INFO"
  EMBEDDING_DEVICE: "cpu"
```

### Secret

```yaml
# k8s/secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: alp-secrets
  namespace: alp
type: Opaque
stringData:
  ALP_API_KEY: "your-secure-api-key"
```

### Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alp-api
  namespace: alp
spec:
  replicas: 1
  selector:
    matchLabels:
      app: alp-api
  template:
    metadata:
      labels:
        app: alp-api
    spec:
      containers:
      - name: api
        image: alp:latest
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: alp-config
        - secretRef:
            name: alp-secrets
        resources:
          requests:
            memory: "8Gi"
            cpu: "2"
          limits:
            memory: "16Gi"
            cpu: "4"
        volumeMounts:
        - name: data
          mountPath: /app/data
        - name: config
          mountPath: /app/config.yaml
          subPath: config.yaml
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: alp-data-pvc
      - name: config
        configMap:
          name: alp-config-file
```

### Service

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: alp-api
  namespace: alp
spec:
  selector:
    app: alp-api
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
```

### Ingress

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: alp-ingress
  namespace: alp
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - alp.your-domain.com
    secretName: alp-tls
  rules:
  - host: alp.your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: alp-api
            port:
              number: 80
```

### GPU Node (Optional)

```yaml
# k8s/deployment-gpu.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alp-api-gpu
  namespace: alp
spec:
  replicas: 1
  selector:
    matchLabels:
      app: alp-api
  template:
    spec:
      containers:
      - name: api
        image: alp:latest
        resources:
          limits:
            nvidia.com/gpu: 1
      nodeSelector:
        accelerator: nvidia-gpu
```

---

## Cloud Deployments

### AWS ECS

```yaml
# ecs-task-definition.json
{
  "family": "alp-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "4096",
  "memory": "16384",
  "containerDefinitions": [
    {
      "name": "alp-api",
      "image": "your-account.dkr.ecr.region.amazonaws.com/alp:latest",
      "essential": true,
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "LOG_LEVEL", "value": "INFO"}
      ],
      "secrets": [
        {
          "name": "ALP_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:alp-api-key"
        }
      ],
      "mountPoints": [
        {
          "sourceVolume": "alp-data",
          "containerPath": "/app/data"
        }
      ]
    }
  ],
  "volumes": [
    {
      "name": "alp-data",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-xxxxx"
      }
    }
  ]
}
```

### Google Cloud Run

```bash
# Build and push to GCR
gcloud builds submit --tag gcr.io/PROJECT_ID/alp

# Deploy
gcloud run deploy alp \
  --image gcr.io/PROJECT_ID/alp \
  --platform managed \
  --region us-central1 \
  --memory 16Gi \
  --cpu 4 \
  --set-env-vars LOG_LEVEL=INFO \
  --set-secrets ALP_API_KEY=alp-api-key:latest
```

### Azure Container Instances

```bash
# Create container
az container create \
  --resource-group alp-rg \
  --name alp-api \
  --image your-registry.azurecr.io/alp:latest \
  --cpu 4 \
  --memory 16 \
  --ports 8000 \
  --environment-variables LOG_LEVEL=INFO \
  --secure-environment-variables ALP_API_KEY=your-key \
  --azure-file-volume-account-name storageaccount \
  --azure-file-volume-account-key key \
  --azure-file-volume-share-name alp-data \
  --azure-file-volume-mount-path /app/data
```

---

## SSL/TLS Configuration

### Generate Self-Signed Certificates (Development)

```bash
# Generate private key and certificate
openssl req -x509 -newkey rsa:4096 \
  -keyout key.pem -out cert.pem \
  -days 365 -nodes \
  -subj "/CN=localhost"
```

### Let's Encrypt (Production)

```bash
# Install certbot
sudo apt install certbot

# Generate certificate
sudo certbot certonly --standalone -d alp.your-domain.com

# Certificates will be at:
# /etc/letsencrypt/live/alp.your-domain.com/fullchain.pem
# /etc/letsencrypt/live/alp.your-domain.com/privkey.pem
```

### Nginx SSL Configuration

```nginx
# nginx.conf
server {
    listen 80;
    server_name alp.your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name alp.your-domain.com;

    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://api:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for long-running LLM requests
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
```

---

## Environment Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| ALP_API_KEY | Yes | - | API authentication key |
| LOG_LEVEL | No | INFO | Logging level |
| EMBEDDING_DEVICE | No | cpu | cuda or cpu |
| ALP_MODEL_PATH | No | - | Custom model path |

### Configuration Files

```yaml
# config.prod.yaml
model:
  llm_model_name: meta-llama/Meta-Llama-3-8B-Instruct
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2
  embedding_device: cuda

security:
  require_authentication: true
  backup_encryption_enabled: true
  max_login_attempts: 3
  lockout_duration_seconds: 300

api:
  host: 0.0.0.0
  port: 8000
  allowed_origins:
    - https://alp.your-domain.com

rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
  strict_mode: true
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] Hardware requirements verified
- [ ] Environment variables configured
- [ ] Configuration files updated
- [ ] SSL certificates obtained
- [ ] Backup storage provisioned
- [ ] Monitoring configured

### Deployment

- [ ] Docker images built
- [ ] Containers running healthy
- [ ] Health checks passing
- [ ] API endpoints accessible
- [ ] HTTPS working correctly

### Post-Deployment

- [ ] Documents ingested
- [ ] Test queries successful
- [ ] Backup created
- [ ] Monitoring alerts configured
- [ ] Documentation updated

---

## Troubleshooting

### Common Issues

**Container fails to start:**
```bash
# Check logs
docker logs alp-api

# Common causes:
# - Missing environment variables
# - Invalid configuration
# - Permission issues
```

**GPU not detected:**
```bash
# Verify GPU access
docker run --gpus all nvidia/cuda:11.8-base nvidia-smi

# Add to docker-compose:
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
```

**Memory issues:**
```bash
# Increase container memory limit
docker-compose -f docker-compose.prod.yml up -d --memory=16g

# Or in docker-compose.yml:
deploy:
  resources:
    limits:
      memory: 16G
```

---

**Prepared by:** ALP Evaluation Team  
**Review Date:** February 2026

---

*Related Documents:*
- [Infrastructure Requirements](13_INFRASTRUCTURE_REQUIREMENTS.md)
- [Disaster Recovery](15_DISASTER_RECOVERY.md)
- [Monitoring & Observability](16_MONITORING_OBSERVABILITY.md)
