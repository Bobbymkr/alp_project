# ALP Project - API Reference

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Development Team  
**Project Version:** 4.0.0  
**API Version:** v1

---

## Overview

ALP provides a RESTful API for all operations. The API is built on FastAPI and provides automatic OpenAPI documentation at runtime.

**Base URL:** `http://localhost:8000`  
**OpenAPI Docs:** `http://localhost:8000/docs`  
**ReDoc:** `http://localhost:8000/redoc`

---

## Authentication

### API Key Authentication

All API requests require authentication via API key.

**Header:** `X-API-Key: your-api-key`

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/status
```

### Setting Up API Key

```bash
# Generate secure API key
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"

# Set environment variable
export ALP_API_KEY="sk-alp-your-key-here"
```

---

## Chat Endpoints

### POST /chat

Submit a single question to the knowledge base.

**Request:**
```json
{
  "question": "What is machine learning?",
  "top_k": 5,
  "similarity_threshold": 0.7,
  "include_sources": true
}
```

**Response:**
```json
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {
      "source": "document.pdf",
      "page": 42,
      "text": "Machine learning is defined as...",
      "similarity": 0.89
    }
  ],
  "confidence": 0.85,
  "processing_time_ms": 5230
}
```

**Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| question | string | Yes | - | The question to answer |
| top_k | integer | No | 5 | Number of sources to retrieve |
| similarity_threshold | float | No | 0.7 | Minimum similarity score |
| include_sources | boolean | No | true | Include source citations |

**Status Codes:**

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Invalid request |
| 401 | Unauthorized |
| 404 | No knowledge base found |

---

### POST /chat/batch

Submit multiple questions in a single request (up to 10).

**Request:**
```json
{
  "questions": [
    "What is machine learning?",
    "What is deep learning?",
    "What are neural networks?"
  ],
  "top_k": 3
}
```

**Response:**
```json
{
  "results": [
    {
      "question": "What is machine learning?",
      "answer": "...",
      "sources": [...],
      "confidence": 0.85
    },
    {
      "question": "What is deep learning?",
      "answer": "...",
      "sources": [...],
      "confidence": 0.82
    }
  ],
  "total_processing_time_ms": 12350
}
```

---

### POST /chat/perspectives

Get multi-perspective analysis of a question.

**Request:**
```json
{
  "question": "Is remote work beneficial?",
  "domain": "workplace"
}
```

**Response:**
```json
{
  "question": "Is remote work beneficial?",
  "perspectives": [
    {
      "stance": "pro",
      "content": "Remote work increases productivity...",
      "confidence": 0.87,
      "sources": [...]
    },
    {
      "stance": "con",
      "content": "Remote work can lead to isolation...",
      "confidence": 0.82,
      "sources": [...]
    },
    {
      "stance": "neutral",
      "content": "The impact depends on...",
      "confidence": 0.75,
      "sources": [...]
    }
  ],
  "conflicts": [
    {
      "id": "conflict-123",
      "description": "Productivity claims conflict"
    }
  ]
}
```

---

## Ingestion Endpoints

### POST /ingest

Process documents from the new_books folder.

**Request:**
```json
{
  "force_reprocess": false,
  "file_filter": "*.pdf"
}
```

**Response:**
```json
{
  "status": "success",
  "processed": 5,
  "skipped": 2,
  "failed": 0,
  "total_chunks": 1234,
  "processing_time_seconds": 45.2
}
```

### POST /ingest/upload

Upload and process a single document.

**Request:**
```
Content-Type: multipart/form-data
file: <binary>
```

**Response:**
```json
{
  "status": "success",
  "filename": "document.pdf",
  "chunks_created": 45,
  "processing_time_seconds": 3.2
}
```

---

## Domain Endpoints

### GET /domains

List all domains.

**Response:**
```json
{
  "domains": [
    {
      "id": "domain-123",
      "name": "Machine Learning",
      "description": "ML concepts and techniques",
      "document_count": 15,
      "status": "active"
    }
  ]
}
```

### POST /domains/request

Request a new domain for learning.

**Request:**
```json
{
  "name": "Quantum Computing",
  "description": "Quantum computing fundamentals",
  "keywords": ["qubits", "superposition", "entanglement"]
}
```

**Response:**
```json
{
  "id": "domain-456",
  "name": "Quantum Computing",
  "status": "pending_approval"
}
```

### GET /domains/{id}/status

Get domain status.

**Response:**
```json
{
  "id": "domain-456",
  "name": "Quantum Computing",
  "status": "active",
  "sources": [
    {
      "id": "source-1",
      "type": "arxiv",
      "status": "approved"
    }
  ],
  "progress": 0.75
}
```

### POST /domains/{id}/sources

Add a source to a domain.

**Request:**
```json
{
  "type": "youtube",
  "url": "https://youtube.com/watch?v=example",
  "auto_approve": false
}
```

### POST /domains/{id}/approve/{source_id}

Approve a pending source.

**Response:**
```json
{
  "status": "approved",
  "source_id": "source-1",
  "domain_id": "domain-456"
}
```

---

## Conflict Endpoints

### GET /conflicts

List all detected conflicts.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| domain | string | all | Filter by domain |
| min_confidence | float | 0.0 | Minimum confidence |
| limit | integer | 50 | Max results |

**Response:**
```json
{
  "conflicts": [
    {
      "id": "conflict-123",
      "topic": "Climate change causes",
      "description": "Conflicting views on primary causes",
      "perspectives": [
        {
          "stance": "pro",
          "summary": "Human activity is primary cause",
          "confidence": 0.89
        },
        {
          "stance": "con",
          "summary": "Natural cycles are primary cause",
          "confidence": 0.72
        }
      ],
      "resolution_suggestions": [
        "Consider temporal context",
        "Evaluate source credibility"
      ]
    }
  ],
  "total": 5
}
```

### GET /conflicts/{id}

Get detailed conflict information.

**Response:**
```json
{
  "id": "conflict-123",
  "topic": "Climate change causes",
  "description": "Conflicting views on primary causes",
  "created_at": "2026-02-23T10:00:00Z",
  "perspectives": [
    {
      "stance": "pro",
      "content": "Full perspective content...",
      "confidence": 0.89,
      "sources": [
        {
          "source": "study.pdf",
          "page": 12,
          "excerpt": "Relevant excerpt..."
        }
      ]
    }
  ],
  "analysis": {
    "agreement_score": 0.35,
    "contradiction_severity": "high",
    "recommended_action": "investigate_sources"
  }
}
```

---

## Status & Health Endpoints

### GET /status

Get system status.

**Response:**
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
    "queries_today": 150
  }
}
```

### GET /health

Simple health check.

**Response:**
```json
{
  "status": "ok"
}
```

---

## Backup Endpoints

### POST /backup

Create a backup.

**Request:**
```json
{
  "description": "Pre-update backup",
  "include_documents": true,
  "include_config": true
}
```

**Response:**
```json
{
  "status": "success",
  "backup_id": "backup-20260223-001",
  "size_mb": 150,
  "created_at": "2026-02-23T10:00:00Z"
}
```

### GET /backup

List available backups.

**Response:**
```json
{
  "backups": [
    {
      "id": "backup-20260223-001",
      "description": "Pre-update backup",
      "size_mb": 150,
      "created_at": "2026-02-23T10:00:00Z"
    }
  ]
}
```

### POST /backup/{id}/restore

Restore from backup.

**Response:**
```json
{
  "status": "success",
  "restored_from": "backup-20260223-001",
  "restored_at": "2026-02-23T12:00:00Z"
}
```

---

## Settings Endpoints

### GET /settings

Get current settings.

**Response:**
```json
{
  "model": {
    "llm_model_name": "meta-llama/Meta-Llama-3-8B-Instruct",
    "embedding_model_name": "sentence-transformers/all-MiniLM-L6-v2",
    "embedding_device": "cpu"
  },
  "rag": {
    "retrieval_top_k": 5,
    "similarity_threshold": 0.7
  }
}
```

### PATCH /settings

Update settings.

**Request:**
```json
{
  "rag": {
    "retrieval_top_k": 10
  }
}
```

**Response:**
```json
{
  "status": "updated",
  "changes": {
    "rag.retrieval_top_k": {
      "old": 5,
      "new": 10
    }
  }
}
```

---

## Metrics Endpoints

### GET /metrics

Get performance metrics.

**Response:**
```json
{
  "queries": {
    "total": 5000,
    "today": 150,
    "avg_latency_ms": 5200
  },
  "documents": {
    "total": 1234,
    "total_chunks": 5678,
    "total_size_mb": 500
  },
  "system": {
    "memory_usage_percent": 45,
    "cpu_usage_percent": 30,
    "gpu_available": true,
    "gpu_memory_percent": 60
  }
}
```

---

## Document Endpoints

### GET /documents

List all documents.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| status | string | all | Filter by status |
| limit | integer | 50 | Max results |
| offset | integer | 0 | Pagination offset |

**Response:**
```json
{
  "documents": [
    {
      "id": "doc-123",
      "filename": "document.pdf",
      "status": "processed",
      "chunks": 45,
      "processed_at": "2026-02-20T10:00:00Z",
      "size_kb": 500
    }
  ],
  "total": 100
}
```

### DELETE /documents/{id}

Delete a document.

**Response:**
```json
{
  "status": "deleted",
  "document_id": "doc-123"
}
```

---

## Error Responses

### Standard Error Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input provided",
    "details": [
      {
        "field": "question",
        "message": "Question cannot be empty"
      }
    ]
  }
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| UNAUTHORIZED | 401 | Invalid or missing API key |
| FORBIDDEN | 403 | Insufficient permissions |
| NOT_FOUND | 404 | Resource not found |
| VALIDATION_ERROR | 400 | Invalid request data |
| PROCESSING_ERROR | 500 | Internal processing error |
| RATE_LIMITED | 429 | Too many requests |

---

## Rate Limiting

| Endpoint Category | Rate Limit |
|-------------------|------------|
| Chat | 100 requests/hour |
| Ingest | 10 requests/hour |
| Other | 1000 requests/hour |

**Rate Limit Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1708694400
```

---

## SDK Examples

### Python

```python
import requests

class ALPClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.headers = {"X-API-Key": api_key}
    
    def chat(self, question: str) -> dict:
        response = requests.post(
            f"{self.base_url}/chat",
            headers=self.headers,
            json={"question": question}
        )
        return response.json()
    
    def ingest(self) -> dict:
        response = requests.post(
            f"{self.base_url}/ingest",
            headers=self.headers
        )
        return response.json()

# Usage
client = ALPClient("http://localhost:8000", "your-api-key")
result = client.chat("What is machine learning?")
print(result["answer"])
```

### JavaScript

```javascript
class ALPClient {
  constructor(baseUrl, apiKey) {
    this.baseUrl = baseUrl;
    this.headers = { 'X-API-Key': apiKey };
  }

  async chat(question) {
    const response = await fetch(`${this.baseUrl}/chat`, {
      method: 'POST',
      headers: { ...this.headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    return response.json();
  }
}

// Usage
const client = new ALPClient('http://localhost:8000', 'your-api-key');
const result = await client.chat('What is machine learning?');
console.log(result.answer);
```

### cURL

```bash
# Chat
curl -X POST http://localhost:8000/chat \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is machine learning?"}'

# Status
curl -H "X-API-Key: your-api-key" http://localhost:8000/status

# Ingest
curl -X POST -H "X-API-Key: your-api-key" http://localhost:8000/ingest
```

---

## OpenAPI Specification

The full OpenAPI specification is available at:
- JSON: `http://localhost:8000/openapi.json`
- YAML: `http://localhost:8000/openapi.yaml`

---

*Related Documents:*
- [Developer Onboarding](09_DEVELOPER_ONBOARDING.md)
- [Technical Architecture](05_TECHNICAL_ARCHITECTURE.md)
- [Testing Strategy](12_TESTING_STRATEGY.md)
