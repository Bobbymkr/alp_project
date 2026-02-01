# ALP Production Deployment Guide

## Table of Contents
1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Quick Start (Docker)](#quick-start-docker)
4. [Manual Deployment](#manual-deployment)
5. [Production Configuration](#production-configuration)
6. [SSL/TLS Setup](#ssltls-setup)
7. [Security Best Practices](#security-best-practices)
8. [Monitoring & Logging](#monitoring--logging)
9. [Backup & Recovery](#backup--recovery)
10. [Troubleshooting](#troubleshooting)
11. [FAQ](#faq)

---

## Overview

This guide covers deploying ALP (Autonomous Learning Partner) in production environments. ALP is a privacy-first, offline-capable RAG-based AI system designed for secure document processing and question answering.

### Deployment Options

1. **Docker (Recommended)**: Easiest deployment with all dependencies containerized
2. **Manual**: Direct installation on Linux server for advanced users
3. **Cloud**: Deploy to AWS, GCP, or Azure using provided templates

### Production Checklist

Before deploying to production, ensure:
- [ ] Generated a secure API key
- [ ] Configured IP whitelist (recommended)
- [ ] Enabled production mode
- [ ] Set up SSL/TLS certificates
- [ ] Configured backups
- [ ] Set up monitoring
- [ ] Tested all endpoints

---

## Prerequisites

### System Requirements

**Minimum** (for small workloads):
- 4 CPU cores
- 8GB RAM
- 50GB disk space
- Ubuntu 20.04 LTS or newer

**Recommended** (for production workloads):
- 8+ CPU cores
- 16GB+ RAM
- 100GB+ SSD disk space
- GPU (optional but recommended for faster processing)

### Software Requirements

- Docker 20.10+ and Docker Compose 2.0+
- Git
- curl

### Network Requirements

- Ports 8000 (API) and 3000 (Frontend) must be accessible
- Outbound HTTPS access for initial model downloads (optional)
- No inbound internet access required after setup (offline-capable)

---

## Quick Start (Docker)

### 1. Clone Repository

```bash
git clone https://github.com/Bobbymkr/alp.git
cd alp
```

### 2. Generate API Key

```bash
# Generate a secure API key
python scripts/generate_api_key.py --description "Production API Key" --save-config

# Or generate without saving to config
python scripts/generate_api_key.py --description "Production API Key" --output-file api_key.txt
```

### 3. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
nano .env
```

Required environment variables:
```bash
ALP_API_KEY=sk-alp-xxxxx-xxxxx  # Your generated API key
```

### 4. Configure Production Mode

Edit `config.yaml` or use `config.production.yaml`:

```bash
# Use production configuration
cp config.production.yaml config.yaml

# Or edit existing config
nano config.yaml
```

Enable production mode:
```yaml
api:
  production_mode: true
  api_key: ${ALP_API_KEY}
  allowed_ips: []  # Add your IPs here for extra security
  require_https: true
```

### 5. Start Production Stack

```bash
# Start with production docker-compose
docker-compose -f docker-compose.prod.yml up -d

# Or use the setup script
./scripts/setup_production.sh
```

### 6. Verify Deployment

```bash
# Check API health
curl http://localhost:8000/health

# Check API status (with authentication)
curl -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/status

# Run health check script
./scripts/health_check.sh
```

### 7. Access Application

- API Documentation: `http://your-server:8000/docs`
- Web Interface: `http://your-server:3000`
- API Base URL: `http://your-server:8000`

---

## Manual Deployment

For advanced users who prefer direct server installation.

### 1. System Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3.11 python3.11-venv python3-pip \
    git curl wget \
    build-essential

# Install Docker (optional but recommended)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

### 2. Application Setup

```bash
# Clone repository
git clone https://github.com/Bobbymkr/alp.git
cd alp

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Generate API key
python scripts/generate_api_key.py --save-config

# Create directories
mkdir -p data/{chroma_db,new_books,backups} logs
```

### 3. Configure Production

Edit `config.yaml`:

```yaml
api:
  production_mode: true
  api_key: ${ALP_API_KEY}
  host: 0.0.0.0
  port: 8000
  allowed_ips: []  # Optional: restrict by IP
  rate_limiting:
    enabled: true
    chat_limit: "30/minute"
    ingest_limit: "5/minute"
  request_logging:
    enabled: true
    log_file: logs/api_access.log

security:
  backup_encryption_enabled: true
  require_authentication: true
```

### 4. Systemd Service Setup

Create `/etc/systemd/system/alp-api.service`:

```ini
[Unit]
Description=ALP API Server
After=network.target

[Service]
Type=simple
User=alp
WorkingDirectory=/opt/alp
Environment=ALP_API_KEY=your-api-key
Environment=PYTHONPATH=/opt/alp
ExecStart=/opt/alp/venv/bin/python -m uvicorn api.app:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable alp-api
sudo systemctl start alp-api
sudo systemctl status alp-api
```

---

## Production Configuration

### API Security Settings

```yaml
api:
  # Production mode enforces strict authentication
  production_mode: true
  
  # API key (use environment variable substitution)
  api_key: ${ALP_API_KEY}
  
  # IP Whitelist (optional but recommended)
  # Only these IPs can access the API in production
  allowed_ips:
    - "10.0.0.0/8"      # Internal network
    - "192.168.1.0/24"  # Office network
  
  # HTTPS enforcement
  require_https: true
  
  # Rate limiting
  rate_limiting:
    enabled: true
    default_limit: "100/minute"
    chat_limit: "30/minute"      # Chat endpoint
    ingest_limit: "5/minute"     # Document ingestion
    upload_limit: "10/minute"    # File uploads
    backup_limit: "3/minute"     # Backup creation
  
  # Request logging
  request_logging:
    enabled: true
    log_file: logs/api_access.log
    log_auth_failures: true
    log_sensitive_data: false  # Never log sensitive data
```

### Security Headers

```yaml
api:
  security_headers:
    enabled: true
    hsts_max_age: 31536000  # 1 year
    content_security_policy: "default-src 'self'"
```

Headers automatically added:
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Strict-Transport-Security` (when HTTPS enabled)

---

## SSL/TLS Setup

### Option 1: Let's Encrypt (Recommended)

```bash
# Install certbot
sudo apt install -y certbot

# Obtain certificate
sudo certbot certonly --standalone -d your-domain.com

# Certificates will be at:
# /etc/letsencrypt/live/your-domain.com/fullchain.pem
# /etc/letsencrypt/live/your-domain.com/privkey.pem
```

Configure docker-compose.prod.yml:

```yaml
services:
  alp-api:
    volumes:
      - /etc/letsencrypt:/etc/letsencrypt:ro
    environment:
      - SSL_CERT=/etc/letsencrypt/live/your-domain.com/fullchain.pem
      - SSL_KEY=/etc/letsencrypt/live/your-domain.com/privkey.pem
```

### Option 2: Reverse Proxy (Nginx)

Create `/etc/nginx/sites-available/alp`:

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

Enable site:

```bash
sudo ln -s /etc/nginx/sites-available/alp /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Security Best Practices

### 1. API Key Management

```bash
# Generate strong key
python scripts/generate_api_key.py --description "Production Key"

# Store in environment (not in config)
export ALP_API_KEY=sk-alp-xxxxx-xxxxx

# Rotate keys periodically
# 1. Generate new key
# 2. Update environment
# 3. Restart service
# 4. Revoke old key
```

### 2. IP Whitelisting

Restrict API access to known IPs:

```yaml
api:
  allowed_ips:
    - "203.0.113.0/24"  # Office network
    - "198.51.100.50"   # VPN server
```

### 3. Network Security

```bash
# Firewall rules (UFW)
sudo ufw default deny incoming
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 443/tcp     # HTTPS
sudo ufw allow from 10.0.0.0/8 to any port 8000  # Internal API access
sudo ufw enable
```

### 4. Audit Logging

Enable comprehensive logging:

```yaml
api:
  request_logging:
    enabled: true
    log_file: logs/api_access.log
    log_auth_failures: true
```

Monitor logs:

```bash
# Watch API access
tail -f logs/api_access.log

# Watch auth failures
tail -f logs/api_access_failures.log

# Search for suspicious activity
grep "401\|403" logs/api_access.log
```

---

## Monitoring & Logging

### Health Checks

```bash
# Built-in health check
curl http://localhost:8000/health

# Full system status
curl -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/status

# System metrics
curl -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/metrics
```

### Log Files

| Log File | Purpose |
|----------|---------|
| `logs/alp.log` | Application logs |
| `logs/api_access.log` | API request logs (JSON format) |
| `logs/api_access_failures.log` | Authentication failures |
| `logs/security_audit.log` | Security events |
| `logs/ingestion_history.json` | Document processing history |

### Monitoring Integration

**Prometheus/Grafana** (advanced):

```yaml
# docker-compose.prod.yml
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
  
  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
```

---

## Backup & Recovery

### Automated Backups

```bash
# Setup daily backup cron job
0 2 * * * /opt/alp/scripts/backup.sh >> /var/log/alp-backup.log 2>&1
```

Backup script features:
- Encrypted backups (if encryption enabled)
- Automatic compression
- Retention policy (configurable)
- Cloud upload support (optional)

### Manual Backup

```bash
# Create backup via API
curl -X POST \
  -H "X-API-Key: $ALP_API_KEY" \
  http://localhost:8000/backup

# Or use CLI
python main.py --backup
```

### Recovery

```bash
# Stop ALP
docker-compose -f docker-compose.prod.yml down

# Restore from backup
# 1. Extract backup to data directory
tar -xzf backup_2024xxxxx.tar.gz -C /opt/alp/

# 2. Restart ALP
docker-compose -f docker-compose.prod.yml up -d

# 3. Verify
curl -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/status
```

---

## Troubleshooting

### API Authentication Issues

**Problem**: Getting 401 Unauthorized

```bash
# Check API key is set
echo $ALP_API_KEY

# Verify key in request
curl -v -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/status

# Check config
grep -A5 "api:" config.yaml
```

**Problem**: IP whitelist blocking requests

```bash
# Check allowed IPs
grep "allowed_ips" config.yaml

# Check request IP in logs
tail -f logs/api_access.log | grep "403"
```

### Rate Limiting Issues

**Problem**: Getting 429 Too Many Requests

```bash
# Check current rate limits
grep -A10 "rate_limiting" config.yaml

# Monitor rate limit headers
curl -i -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/status
```

### Container Issues

**Problem**: Container won't start

```bash
# Check logs
docker-compose -f docker-compose.prod.yml logs alp-api

# Verify environment
docker-compose -f docker-compose.prod.yml config

# Restart with debug
docker-compose -f docker-compose.prod.yml up  # without -d to see output
```

### Database Issues

**Problem**: ChromaDB errors

```bash
# Check ChromaDB directory
ls -la data/chroma_db/

# Verify permissions
chown -R 1000:1000 data/

# Check disk space
df -h
```

---

## FAQ

**Q: Do I need internet access?**
A: Only for initial setup and model downloads. After setup, ALP runs 100% offline.

**Q: How do I update ALP?**
A: 
```bash
git pull
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d --build
```

**Q: Can I run multiple instances?**
A: Yes, use different ports and data directories:
```bash
API_PORT=8001 docker-compose -f docker-compose.prod.yml up -d
```

**Q: How do I add documents?**
A: 
1. Upload via API: `POST /upload` then `POST /ingest`
2. Copy files to `data/new_books/` and run ingestion
3. Use web interface upload feature

**Q: What if I forget my API key?**
A: Generate a new one:
```bash
python scripts/generate_api_key.py --save-config
```

**Q: Can I disable authentication?**
A: Only in development mode. Production mode requires authentication.

**Q: How do I monitor performance?**
A: Use the metrics endpoint:
```bash
curl -H "X-API-Key: $ALP_API_KEY" http://localhost:8000/metrics
```

---

## Support

For additional help:
- Check logs in `logs/`
- Review [USER_GUIDE.md](USER_GUIDE.md)
- Open an issue on GitHub
- Contact: bobby@example.com

---

**Last Updated**: 2026-02-01  
**Version**: ALP 4.0.0 Production Guide  
**Status**: Production Ready
