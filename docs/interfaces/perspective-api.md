# Multi-Perspective API Reference

**Version:** 1.2.0  
**Last Updated:** 2026-02-16

This document provides detailed API documentation for the Multi-Perspective Intelligence System endpoints.

---

## Overview

The Multi-Perspective API provides endpoints for:
- Multi-perspective chat with pro/con analysis
- Domain management for active learning
- Conflict detection and browsing

### Base URL

```
http://localhost:8000
```

### Authentication

All endpoints require API key authentication via the `X-API-Key` header:

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/domains
```

### Rate Limits

| Endpoint | Limit |
|----------|-------|
| `/chat/perspectives` | 10 requests/minute |
| `/domains/*` | 30 requests/minute |
| `/conflicts/*` | 30 requests/minute |

---

## Endpoints

### POST /chat/perspectives

Multi-perspective chat with pro/con analysis.

**Authentication:** Required

**Request Body:**

```json
{
  "query": "What are the pros and cons of index funds?",
  "domain": "finance"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | string | Yes | The question to analyze |
| `domain` | string | No | Domain filter (e.g., "finance", "health") |

**Response (200):**

```json
{
  "question": "What are the pros and cons of index funds?",
  "synthesis": "Index funds offer low costs and diversification...",
  "perspectives": {
    "pro": [
      {
        "content": "Low expense ratios...",
        "source": "finance_guide.pdf",
        "confidence": 0.85
      }
    ],
    "con": [
      {
        "content": "Limited flexibility...",
        "source": "investment_analysis.pdf",
        "confidence": 0.78
      }
    ],
    "neutral": []
  },
  "conflicts": [
    {
      "topic": "Index fund flexibility",
      "consensus_score": 0.35
    }
  ],
  "confidences": {
    "pro": 0.82,
    "con": 0.75,
    "neutral": 0.0
  },
  "has_conflicts": true,
  "dominant_perspective": "pro",
  "sources": [
    {
      "file": "finance_guide.pdf",
      "page": "12",
      "similarity": 0.92,
      "perspective": "pro"
    }
  ],
  "metadata": {}
}
```

| Field | Type | Description |
|-------|------|-------------|
| `question` | string | Original question |
| `synthesis` | string | Balanced answer synthesizing all perspectives |
| `perspectives` | object | Chunks grouped by perspective type |
| `conflicts` | array | Detected conflict clusters |
| `confidences` | object | Confidence scores per perspective (0.0-1.0) |
| `has_conflicts` | boolean | Whether conflicts were detected |
| `dominant_perspective` | string | Perspective with highest confidence |
| `sources` | array | Source documents used |

**Error Responses:**

| Status | Description |
|--------|-------------|
| 401 | Invalid or missing API key |
| 503 | Perspective module not available |
| 500 | Processing error |

**Example:**

```bash
curl -X POST http://localhost:8000/chat/perspectives \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"query": "Is AI dangerous?", "domain": "technology"}'
```

---

### GET /domains

List all configured knowledge domains.

**Authentication:** Required

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 50 | Maximum records to return |

**Response (200):**

```json
{
  "domains": [
    {
      "domain_id": "finance",
      "name": "Finance & Investing",
      "status": "active",
      "total_chunks": 150,
      "sources_count": 5
    }
  ],
  "total_count": 1
}
```

**Example:**

```bash
curl -H "X-API-Key: your-api-key" \
  "http://localhost:8000/domains?skip=0&limit=10"
```

---

### POST /domains/request

Request a new knowledge domain for active learning.

**Authentication:** Required

**Request Body:**

```json
{
  "domain_id": "healthcare_ai",
  "name": "Healthcare AI",
  "description": "AI applications in healthcare and medicine"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `domain_id` | string | Yes | Unique identifier (lowercase, no spaces) |
| `name` | string | Yes | Human-readable name |
| `description` | string | No | Domain description |

**Response (201):**

```json
{
  "domain_id": "healthcare_ai",
  "name": "Healthcare AI",
  "description": "AI applications in healthcare and medicine",
  "status": "requested"
}
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 400 | Domain already exists or invalid input |

**Example:**

```bash
curl -X POST http://localhost:8000/domains/request \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"domain_id": "climate", "name": "Climate Science", "description": "Climate change research"}'
```

---

### GET /domains/{domain_id}/status

Get status of a specific domain.

**Authentication:** Required

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `domain_id` | string | Domain identifier |

**Response (200):**

```json
{
  "domain_id": "finance",
  "name": "Finance & Investing",
  "status": "active",
  "total_chunks": 150,
  "perspectives": {
    "pro": 45,
    "con": 38,
    "neutral": 67
  },
  "conflict_clusters": 12,
  "sources": {
    "total": 5,
    "pending": 1,
    "approved": 3,
    "ingested": 3
  },
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-02-10T14:45:00Z"
}
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 404 | Domain not found |

**Example:**

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/domains/finance/status
```

---

### POST /domains/{domain_id}/sources

Add a source to a domain for approval.

**Authentication:** Required

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `domain_id` | string | Domain identifier |

**Request Body:**

```json
{
  "source_type": "arxiv",
  "url_or_path": "https://arxiv.org/abs/2301.12345",
  "title": "Modern Portfolio Theory Revisited",
  "author_or_channel": "Journal of Finance"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source_type` | string | Yes | Type: arxiv, youtube, pdf, web, etc. |
| `url_or_path` | string | Yes | URL or file path |
| `title` | string | Yes | Source title |
| `author_or_channel` | string | No | Author or channel name |

**Response (200):**

```json
{
  "source_id": "src_abc123",
  "domain_id": "finance",
  "status": "pending_approval"
}
```

**Example:**

```bash
curl -X POST http://localhost:8000/domains/finance/sources \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"source_type": "pdf", "url_or_path": "/docs/investment.pdf", "title": "Investment Guide"}'
```

---

### POST /domains/{domain_id}/approve/{source_id}

Approve a source for ingestion.

**Authentication:** Required

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `domain_id` | string | Domain identifier |
| `source_id` | string | Source identifier |

**Response (200):**

```json
{
  "success": true,
  "source_id": "src_abc123",
  "status": "approved"
}
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 404 | Domain or source not found |

**Example:**

```bash
curl -X POST http://localhost:8000/domains/finance/approve/src_abc123 \
  -H "X-API-Key: your-api-key"
```

---

### GET /conflicts

List all conflict clusters.

**Authentication:** Required

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `domain` | string | all | Filter by domain |
| `skip` | integer | 0 | Number to skip |
| `limit` | integer | 50 | Max results |

**Response (200):**

```json
{
  "conflicts": [
    {
      "cluster_id": "conflict_001",
      "topic": "Index fund flexibility",
      "domain": "finance",
      "consensus_score": 0.35,
      "pro_strength": 0.82,
      "con_strength": 0.75
    }
  ],
  "total_count": 1
}
```

**Example:**

```bash
curl -H "X-API-Key: your-api-key" \
  "http://localhost:8000/conflicts?domain=finance&limit=10"
```

---

### GET /conflicts/{conflict_id}

Get detailed information about a conflict cluster.

**Authentication:** Required

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `conflict_id` | string | Conflict cluster ID |

**Response (200):**

```json
{
  "conflict_id": "conflict_001",
  "topic": "Index fund flexibility",
  "domain": "finance",
  "pro_chunks": ["chunk_001", "chunk_002"],
  "con_chunks": ["chunk_003"],
  "pro_strength": 0.82,
  "con_strength": 0.75,
  "consensus_score": 0.35,
  "created_at": "2026-02-01T10:00:00Z"
}
```

**Example:**

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/conflicts/conflict_001
```

---

## Python Examples

### Using requests library

```python
import requests

API_KEY = "your-api-key"
BASE_URL = "http://localhost:8000"
headers = {"X-API-Key": API_KEY}

# Multi-perspective chat
response = requests.post(
    f"{BASE_URL}/chat/perspectives",
    headers=headers,
    json={"query": "What are the pros and cons of index funds?", "domain": "finance"}
)
print(response.json())

# List domains
response = requests.get(f"{BASE_URL}/domains", headers=headers)
print(response.json())

# Request new domain
response = requests.post(
    f"{BASE_URL}/domains/request",
    headers=headers,
    json={
        "domain_id": "healthcare",
        "name": "Healthcare AI",
        "description": "AI in healthcare"
    }
)
print(response.json())
```

### Using OpenAI Python SDK (with custom client)

```python
from openai import OpenAI

# ALP uses OpenAI-compatible API
client = OpenAI(
    api_key="your-api-key",
    base_url="http://localhost:8000/v1"
)

response = client.chat.completions.create(
    model="alp-perspective",
    messages=[
        {"role": "user", "content": "What are the pros and cons of index funds?"}
    ],
    extra_body={
        "domain": "finance",
        "return_perspectives": True
    }
)
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Invalid API key |
| 404 | Not Found - Resource doesn't exist |
| 405 | Method Not Allowed |
| 422 | Validation Error |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## Changelog

| Version | Changes |
|---------|---------|
| 1.2.0 | Initial release of Multi-Perspective API |
| 1.1.0 | Added domain management endpoints |
| 1.0.0 | Base API release |
