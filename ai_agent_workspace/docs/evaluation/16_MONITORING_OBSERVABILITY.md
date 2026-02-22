# ALP Project - Monitoring & Observability

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Platform Teams  
**Project Version:** 4.0.0

---

## Overview

This document defines the monitoring and observability strategy for ALP, including metrics collection, logging, alerting, and dashboarding.

---

## Observability Pillars

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY ARCHITECTURE                           │
└─────────────────────────────────────────────────────────────────────────┘

   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
   │   METRICS   │     │    LOGS     │     │   TRACES    │
   │             │     │             │     │             │
   │ Prometheus  │     │    Loki     │     │   Jaeger    │
   └──────┬──────┘     └──────┬──────┘     └──────┬──────┘
          │                   │                   │
          └───────────────────┴───────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │    Grafana      │
                    │  (Dashboards)   │
                    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  Alertmanager   │
                    │   (Alerting)    │
                    └─────────────────┘
```

---

## Metrics

### System Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `cpu_usage_percent` | CPU utilization | > 80% |
| `memory_usage_percent` | Memory utilization | > 85% |
| `disk_usage_percent` | Disk utilization | > 85% |
| `network_io_bytes` | Network throughput | Varies |
| `gpu_memory_percent` | GPU memory (if applicable) | > 90% |

### Application Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `alp_requests_total` | Total API requests | N/A |
| `alp_request_duration_seconds` | Request latency | P95 > 10s |
| `alp_requests_in_flight` | Active requests | > 50 |
| `alp_documents_total` | Document count | N/A |
| `alp_chunks_total` | Vector chunk count | N/A |
| `alp_errors_total` | Error count | > 10/min |

### Model Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `alp_model_load_seconds` | Model load time | > 60s |
| `alp_inference_duration_seconds` | LLM inference time | P95 > 30s |
| `alp_embedding_duration_seconds` | Embedding time | P95 > 1s |
| `alp_gpu_memory_used_bytes` | GPU memory used | > 90% capacity |

### Business Metrics

| Metric | Description | Purpose |
|--------|-------------|---------|
| `alp_queries_total` | Total queries | Usage tracking |
| `alp_documents_ingested_total` | Documents processed | Content growth |
| `alp_avg_confidence_score` | Average confidence | Quality indicator |
| `alp_sources_cited_total` | Citations provided | Transparency |

---

## Prometheus Configuration

### Prometheus Setup

```yaml
# prometheus/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

rule_files:
  - /etc/prometheus/alerts.yml

scrape_configs:
  - job_name: 'alp-api'
    static_configs:
      - targets: ['alp-api:8000']
    metrics_path: '/metrics'
    
  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']
      
  - job_name: 'cadvisor'
    static_configs:
      - targets: ['cadvisor:8080']
```

### Custom Metrics Implementation

```python
# src/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Counters
REQUESTS_TOTAL = Counter(
    'alp_requests_total',
    'Total API requests',
    ['endpoint', 'method', 'status']
)

QUERIES_TOTAL = Counter(
    'alp_queries_total',
    'Total chat queries processed',
    ['result']
)

# Histograms
REQUEST_DURATION = Histogram(
    'alp_request_duration_seconds',
    'Request duration in seconds',
    ['endpoint'],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60]
)

INFERENCE_DURATION = Histogram(
    'alp_inference_duration_seconds',
    'LLM inference duration',
    buckets=[1, 2, 5, 10, 20, 30, 60]
)

# Gauges
DOCUMENTS_TOTAL = Gauge(
    'alp_documents_total',
    'Total documents in knowledge base'
)

ACTIVE_CONNECTIONS = Gauge(
    'alp_active_connections',
    'Active connections'
)
```

---

## Logging

### Log Levels

| Level | Usage |
|-------|-------|
| DEBUG | Detailed debugging information |
| INFO | General operational messages |
| WARNING | Warning conditions |
| ERROR | Error conditions |
| CRITICAL | Critical failures |

### Log Format

```python
# Log format configuration
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s - %(extra)s'

# Structured logging
{
    "timestamp": "2026-02-23T10:00:00Z",
    "level": "INFO",
    "logger": "src.chat",
    "message": "Query processed successfully",
    "request_id": "abc-123",
    "duration_ms": 5230,
    "user_id": "user-456"
}
```

### Log Locations

| Log File | Purpose | Retention |
|----------|---------|-----------|
| `logs/alp.log` | Application logs | 30 days |
| `logs/security_audit.log` | Security events | 90 days |
| `logs/ingestion.log` | Document processing | 30 days |
| `logs/performance.log` | Performance metrics | 7 days |

### Log Rotation

```yaml
# config.yaml
logs:
  max_file_size_mb: 500
  rotation_trigger: SIZE_LIMIT
  archive_format: ZIP
  archive_folder: logs/archive
```

---

## Alerting

### Alert Rules

```yaml
# prometheus/alerts.yml
groups:
  - name: alp-alerts
    rules:
      # High latency alert
      - alert: HighQueryLatency
        expr: histogram_quantile(0.95, alp_request_duration_seconds_bucket) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High query latency detected"
          description: "95th percentile latency is {{ $value }}s"
      
      # Error rate alert
      - alert: HighErrorRate
        expr: rate(alp_errors_total[5m]) > 0.1
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors/sec"
      
      # Memory alert
      - alert: HighMemoryUsage
        expr: memory_usage_percent > 90
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage"
          description: "Memory usage is {{ $value }}%"
      
      # Disk space alert
      - alert: LowDiskSpace
        expr: disk_usage_percent > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Low disk space"
          description: "Disk usage is {{ $value }}%"
      
      # Service down alert
      - alert: ServiceDown
        expr: up{job="alp-api"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "ALP API service is down"
          description: "Service has been down for more than 1 minute"
      
      # GPU memory alert
      - alert: HighGPUMemory
        expr: alp_gpu_memory_used_bytes / alp_gpu_memory_total_bytes > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High GPU memory usage"
          description: "GPU memory usage is {{ $value | humanizePercentage }}"
```

### Alertmanager Configuration

```yaml
# alertmanager/alertmanager.yml
global:
  smtp_smarthost: 'smtp.example.com:587'
  smtp_from: 'alerts@alp.example.com'
  smtp_auth_username: 'alerts@alp.example.com'
  smtp_auth_password: 'password'

route:
  receiver: 'default'
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - match:
        severity: critical
      receiver: 'critical'
    - match:
        severity: warning
      receiver: 'warning'

receivers:
  - name: 'default'
    email_configs:
      - to: 'team@example.com'
  
  - name: 'critical'
    email_configs:
      - to: 'oncall@example.com'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/xxx'
        channel: '#alerts-critical'
  
  - name: 'warning'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/xxx'
        channel: '#alerts'
```

---

## Dashboards

### Main Dashboard Panels

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        ALP MAIN DASHBOARD                               │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │  System Health  │  │  Request Rate   │  │  Error Rate     │          │
│  │     ✓ OK        │  │    150/min      │  │     0.2%        │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                    Request Latency (P95)                          │   │
│  │  ▁▂▃▄▅▆▇█▇▆▅▄▃▂▁▁▂▃▄▅▆▇█▇▆▅▄▃▂▁▁▂▃▄▅▆▇                          │   │
│  │  Current: 3.2s   Avg: 4.1s   Max: 12.5s                          │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────┐  ┌─────────────────────────────┐       │
│  │     Memory Usage            │  │     CPU Usage               │       │
│  │  ████████████████░░░░  65%  │  │  ████████░░░░░░░░░░░░  35%  │       │
│  └─────────────────────────────┘  └─────────────────────────────┘       │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                    Documents & Queries                            │   │
│  │  Documents: 1,234   Chunks: 56,789   Queries Today: 456          │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### Grafana Dashboard JSON

```json
{
  "dashboard": {
    "title": "ALP Monitoring",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(alp_requests_total[5m])",
            "legendFormat": "{{endpoint}}"
          }
        ]
      },
      {
        "title": "Latency",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(alp_request_duration_seconds_bucket[5m]))",
            "legendFormat": "P95"
          },
          {
            "expr": "histogram_quantile(0.50, rate(alp_request_duration_seconds_bucket[5m]))",
            "legendFormat": "P50"
          }
        ]
      }
    ]
  }
}
```

---

## Health Endpoints

### /health

Simple health check for load balancers.

```json
{
  "status": "ok"
}
```

### /status

Detailed system status.

```json
{
  "status": "healthy",
  "version": "4.0.0",
  "uptime_seconds": 86400,
  "components": {
    "database": "healthy",
    "llm": "healthy",
    "embeddings": "healthy"
  },
  "metrics": {
    "documents": 1234,
    "chunks": 5678,
    "queries_today": 150,
    "avg_latency_ms": 5200
  }
}
```

### /metrics

Prometheus metrics endpoint.

```
# HELP alp_requests_total Total API requests
# TYPE alp_requests_total counter
alp_requests_total{endpoint="/chat",method="POST",status="200"} 1234

# HELP alp_request_duration_seconds Request duration
# TYPE alp_request_duration_seconds histogram
alp_request_duration_seconds_bucket{endpoint="/chat",le="0.1"} 10
alp_request_duration_seconds_bucket{endpoint="/chat",le="1"} 50
alp_request_duration_seconds_bucket{endpoint="/chat",le="5"} 200
```

---

## Observability Stack Deployment

### Docker Compose

```yaml
# docker-compose.observability.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - ./prometheus/alerts.yml:/etc/prometheus/alerts.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
    restart: always

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./grafana/datasources:/etc/grafana/provisioning/datasources
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    restart: always

  alertmanager:
    image: prom/alertmanager:latest
    ports:
      - "9093:9093"
    volumes:
      - ./alertmanager/alertmanager.yml:/etc/alertmanager/alertmanager.yml
    restart: always

  node-exporter:
    image: prom/node-exporter:latest
    ports:
      - "9100:9100"
    restart: always

volumes:
  prometheus_data:
  grafana_data:
```

---

## Monitoring Checklist

### Daily Checks

- [ ] Check Grafana dashboard for anomalies
- [ ] Review error rates
- [ ] Verify backup completion
- [ ] Check disk space

### Weekly Checks

- [ ] Review alert history
- [ ] Analyze performance trends
- [ ] Check log file sizes
- [ ] Verify retention policies

### Monthly Checks

- [ ] Review and tune alert thresholds
- [ ] Analyze capacity trends
- [ ] Update dashboards as needed
- [ ] Test alert delivery

---

**Prepared by:** ALP Evaluation Team  
**Review Date:** February 2026

---

*Related Documents:*
- [Infrastructure Requirements](13_INFRASTRUCTURE_REQUIREMENTS.md)
- [Deployment Guide](14_DEPLOYMENT_GUIDE.md)
- [Disaster Recovery](15_DISASTER_RECOVERY.md)
