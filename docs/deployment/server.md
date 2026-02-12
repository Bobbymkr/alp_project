# Server Deployment Guide

This document explains how to deploy ALP on a Linux server.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** System Administrators, DevOps
**Related Documents:** [Cloud Deployment](cloud.md), [Docker Production](docker-production.md)

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Service Setup](#service-setup)
4. [Web Server](#web-server)
5. [Firewall](#firewall)
6. [SSL Certificate](#ssl-certificate)

---

## Prerequisites

### Server Requirements

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4 GB | 16 GB |
| Storage | 20 GB | 100+ GB SSD |
| GPU | Optional | NVIDIA GPU |

### Software Requirements

- Ubuntu 20.04 LTS or later
- Python 3.8+
- Git
- Nginx (for reverse proxy)
- Certbot (for SSL)

### Network Requirements

- Port 80 (HTTP, for Certbot)
- Port 443 (HTTPS, optional)
- Port 8000 (ALP API, if not using Nginx)

---

## Installation

### Step 1: Update System

```bash
sudo apt update
sudo apt upgrade -y
```

### Step 2: Install Dependencies

```bash
# Install Python and tools
sudo apt install -y python3 python3-pip python3-venv git

# Install Nginx
sudo apt install -y nginx

# Install Certbot
sudo apt install -y certbot python3-certbot-nginx
```

### Step 3: Create User

```bash
# Create ALP user
sudo adduser alp
sudo usermod -aG sudo alp

# Switch to ALP user
sudo su - alp
```

### Step 4: Clone Repository

```bash
git clone https://github.com/Bobbymkr/alp.git
cd alp
```

### Step 5: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e .
pip install -e ".[dev]"
```

### Step 6: Configure

```bash
# Copy config file
cp config.yaml.example config.yaml

# Edit config
nano config.yaml
```

**Important config settings:**

```yaml
api:
  host: 127.0.0.1  # Only allow local access
  port: 8000

model:
  embedding_device: cpu  # Or cuda if GPU available
```

### Step 7: Test Installation

```bash
# Test CLI
python main.py --help

# Test API (in background)
uvicorn api.app:app --host 127.0.0.1 --port 8000 &
```

---

## Service Setup

### Create Systemd Service

```bash
# Create service file
sudo nano /etc/systemd/system/alp.service
```

**Service file content:**

```ini
[Unit]
Description=ALP (Autonomous Learning Partner)
After=network.target

[Service]
Type=simple
User=alp
Group=alp
WorkingDirectory=/home/alp/alp
Environment="PATH=/home/alp/alp/venv/bin"
Environment="ALP_API_KEY=your-api-key-here"
Environment="ALP_SECRET_KEY=your-secret-key-here"
ExecStart=/home/alp/alp/venv/bin/uvicorn api.app:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Enable and Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service
sudo systemctl enable alp

# Start service
sudo systemctl start alp

# Check status
sudo systemctl status alp
```

### View Logs

```bash
# View logs
sudo journalctl -u alp -f

# View recent logs
sudo journalctl -u alp -n 100
```

### Manage Service

```bash
# Stop
sudo systemctl stop alp

# Start
sudo systemctl start alp

# Restart
sudo systemctl restart alp

# Reload (config changes)
sudo systemctl reload alp
```

---

## Web Server

### Configure Nginx

```bash
# Create Nginx config
sudo nano /etc/nginx/sites-available/alp
```

**Nginx config:**

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name your-domain.com;

    # SSL configuration (see SSL section)
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # ALP API proxy
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # API docs
    location /docs {
        proxy_pass http://127.0.0.1:8000/docs;
    }

    # Static files (frontend)
    location /static {
        alias /home/alp/alp/frontend/dist;
    }
}
```

### Enable Site

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/alp /etc/nginx/sites-enabled/

# Test config
sudo nginx -t

# Reload Nginx
sudo systemctl reload nginx
```

### Add Basic Auth (Optional)

```bash
# Create password file
sudo apt install -y apache2-utils
sudo htpasswd -c /etc/nginx/.htpasswd admin

# Add to Nginx config
auth_basic "Restricted";
auth_basic_user_file /etc/nginx/.htpasswd;
```

---

## Firewall

### Configure UFW

```bash
# Install UFW
sudo apt install -y ufw

# Allow SSH
sudo ufw allow ssh

# Allow HTTP/HTTPS
sudo ufw allow 80
sudo ufw allow 443

# Allow Nginx
sudo ufw allow 'Nginx Full'

# Enable firewall
sudo ufw enable

# Check status
sudo ufw status
```

### IP Whitelist (Optional)

```bash
# Allow specific IPs only
sudo ufw allow from 192.168.1.0/24 to any port 8000

# Deny all other access
sudo ufw default deny
```

---

## SSL Certificate

### Get SSL Certificate

```bash
# Get certificate
sudo certbot --nginx -d your-domain.com

# Test auto-renewal
sudo certbot renew --dry-run
```

### Auto-Renewal

```bash
# Check timer
sudo systemctl list-timers | grep certbot

# Add renewal cron job
sudo crontab -e
```

**Add line:**

```
0 0,12 * * * /usr/bin/certbot renew --quiet
```

---

## Related Documents

- [Cloud Deployment](cloud.md) - Cloud platform deployment
- [Docker Production](docker-production.md) - Docker deployment
- [Security](security.md) - Security configuration
- [Performance](performance.md) - Performance tuning
