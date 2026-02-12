# Cloud Deployment Guide

This document explains how to deploy ALP on cloud platforms.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** DevOps, Cloud Engineers
**Related Documents:** [Server Deployment](server.md), [Docker Production](docker-production.md)

---

## Table of Contents

1. [AWS Deployment](#aws-deployment)
2. [Google Cloud Deployment](#google-cloud-deployment)
3. [Azure Deployment](#azure-deployment)
4. [General Tips](#general-tips)

---

## AWS Deployment

### EC2 Setup

#### Step 1: Launch Instance

1. Open AWS Console
2. Go to EC2
3. Click "Launch Instance"
4. Choose Ubuntu 20.04 LTS
5. Choose instance type (t3.medium minimum)

#### Step 2: Configure Security Group

| Port | Source | Purpose |
|------|--------|---------|
| 22 | 0.0.0.0/0 | SSH |
| 80 | 0.0.0.0/0 | HTTP |
| 443 | 0.0.0.0/0 | HTTPS |

#### Step 3: Connect to Instance

```bash
ssh -i your-key.pem ubuntu@your-ip-address
```

#### Step 4: Install ALP

```bash
# Update system
sudo apt update
sudo apt upgrade -y

# Install Docker
sudo apt install -y docker.io docker-compose
sudo usermod -aG docker ubuntu

# Clone repository
git clone https://github.com/Bobbymkr/alp.git
cd alp
```

#### Step 5: Configure

```bash
cp config.yaml.example config.yaml
nano config.yaml
```

```yaml
api:
  host: 0.0.0.0
  port: 8000

model:
  embedding_device: cpu
```

#### Step 6: Run with Docker

```bash
# Build image
docker build -t alp .

# Run container
docker run -d \
  --name alp \
  -p 8000:8000 \
  -v alp_data:/data \
  -e ALP_API_KEY=your-key \
  alp
```

### AWS Cost Notes

| Resource | Cost (approx) |
|----------|--------------|
| t3.medium | $0.04/hour |
| t3.xlarge | $0.17/hour |
| EBS 50GB | $2.50/month |

---

## Google Cloud Deployment

### Cloud Run Setup

#### Step 1: Create Project

1. Open Google Cloud Console
2. Create new project
3. Enable Cloud Run API

#### Step 2: Build Container

```bash
# Authenticate
gcloud auth login
gcloud auth configure-docker

# Build image
docker build -t gcr.io/PROJECT-ID/alp .

# Push to Container Registry
docker push gcr.io/PROJECT-ID/alp
```

#### Step 3: Deploy to Cloud Run

```bash
gcloud run deploy alp \
  --image gcr.io/PROJECT-ID/alp \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8000 \
  --set-env-vars ALP_API_KEY=your-key
```

### Cloud Storage Setup

#### Create Storage Bucket

```bash
# Create bucket
gsutil mb gs://alp-data-bucket

# Set lifecycle (keep 7 days of backups)
cat > policy.json <<EOF
{
  "rule": [
    {
      "action": {"type": "Delete"},
      "condition": {"age": 7}
    }
  ]
}
EOF

gsutil lifecycle set policy.json gs://alp-data-bucket
```

### Google Cloud Cost Notes

| Resource | Cost (approx) |
|----------|--------------|
| Cloud Run | $0.000024/second |
| Cloud Storage | $0.02/GB/month |

---

## Azure Deployment

### Container Instances Setup

#### Step 1: Create Resource Group

```bash
az group create --name alp-rg --location eastus
```

#### Step 2: Create Container

```bash
az container create \
  --resource-group alp-rg \
  --name alp \
  --image alp:latest \
  --ip-address Public \
  --ports 8000 \
  --environment-variables ALP_API_KEY=your-key \
  --azure-file-volume-share-name alpshare \
  --azure-file-volume-account-name storageaccountname \
  --azure-file-volume-account-key storageaccountkey
```

#### Step 3: Configure Storage

```bash
# Create storage account
az storage account create \
  --name storageaccountname \
  --resource-group alp-rg \
  --location eastus \
  --sku Standard_LRS

# Create file share
az storage share create --name alpshare \
  --account-name storageaccountname
```

### Azure Cost Notes

| Resource | Cost (approx) |
|----------|--------------|
| Container Instance | $0.01/hour |
| Storage Account | $0.05/GB/month |

---

## General Tips

### Cost Optimization

1. Use spot instances for non-critical workloads
2. Set up auto-scaling
3. Use smaller instance types for development
4. Delete unused resources

### Auto-Scaling (AWS Example)

```yaml
# autoscaling.yaml
AWSTemplateFormatVersion: '2010-09-09'
Resources:
  ALPAsg:
    Type: AWS::AutoScaling::AutoScalingGroup
    Properties:
      MinSize: 1
      MaxSize: 5
      DesiredCapacity: 1
      LaunchConfigurationName: ALPLaunchConfig
```

### Monitoring

#### Set Up CloudWatch (AWS)

```bash
# Create dashboard
aws cloudwatch put-dashboard \
  --dashboard-name ALP \
  --dashboard-body file://monitoring/dashboard.json
```

### Backup Strategy

#### Cross-Region Backup

```bash
# Copy to another region
aws s3 sync s3://alp-backup s3://alp-backup-dr \
  --source-region us-east-1 \
  --region us-west-2
```

---

## Related Documents

- [Server Deployment](server.md) - Linux server deployment
- [Docker Production](docker-production.md) - Docker deployment
- [Security](security.md) - Security configuration
- [Performance](performance.md) - Performance tuning
