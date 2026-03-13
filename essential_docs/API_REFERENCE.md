# ALP API Reference

## Overview

ALP provides a comprehensive REST API built with FastAPI. The API allows programmatic access to all core functionality including document ingestion, chat, multi-perspective analysis, and domain management.

**Base URL**: `http://localhost:8000`
**Documentation**: `http://localhost:8000/docs`

---

## Authentication

All endpoints (except `/` and `/health`) require API key authentication.

### API Key Header

```
Header: X-API-Key
Value: your-api-key
```

### Generating a Secure API Key

```bash
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
```

### Setting the API Key

```bash
# Option 1: Environment variable
export ALP_API_KEY=sk-alp-your-secure-key

# Option 2: .env file
echo "ALP_API_KEY=sk-alp-your-secure-key" > .env
```

---

## Base Endpoints

### Root
```
GET /
```
Returns API version and available endpoints.

**Response**:
```json
{
  "name": "ALP - Autonomous Learning Partner",
  "version": "4.1.0",
  "endpoints": ["/chat", "/documents", "/ingest", ...]
}
```

### Health Check
```
GET /health
```
Health check for monitoring/load balancers. Does not require authentication.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2026-03-13T10:00:00Z"
}
```

---

## Chat Endpoints

### Ask Question
```
POST /chat
```
Ask a question using the RAG pipeline.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "query": "What are the main risks in this document?",
  "conversation_id": "optional-conversation-id"
}
```

**Response**:
```json
{
  "answer": "The main risks are...",
  "sources": [
    {
      "document": "report.pdf",
      "page": 3,
      "chunk": "The market shows high volatility...",
      "similarity": 0.85
    }
  ],
  "conversation_id": "conv-123"
}
```

### Batch Chat
```
POST /chat/batch
```
Process multiple chat queries in parallel (max 10).

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "queries": [
    "What is this document about?",
    "What are the key findings?",
    "Summarize the conclusions"
  ]
}
```

**Response**:
```json
{
  "results": [
    {
      "query": "What is this document about?",
      "answer": "This document discusses...",
      "sources": [...]
    },
    ...
  ]
}
```

### Multi-Perspective Chat
```
POST /chat/perspectives
```
Get balanced analysis with pro/con/neutral perspectives.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "query": "What are different viewpoints on AI regulation?"
}
```

**Response**:
```json
{
  "synthesis": "AI regulation is a complex topic with multiple viewpoints...",
  "perspectives": {
    "pro": [
      {
        "viewpoint": "Framework needed for accountability",
        "source": "TechPolicy Weekly",
        "confidence": 0.92
      },
      ...
    ],
    "con": [
      {
        "viewpoint": "Stifles innovation",
        "source": "Innovation First",
        "confidence": 0.88
      }
    ],
    "neutral": [
      {
        "viewpoint": "Needs balanced approach",
        "source": "Brookings Institute",
        "confidence": 0.85
      }
    ]
  },
  "conflicts": [
    {
      "topic": "Innovation vs Regulation",
      "pro观点": "Stifles innovation",
      "con观点": "Framework needed for accountability"
    }
  ],
  "confidence": 0.87,
  "sources_count": 12
}
```

---

## Document Endpoints

### Upload Document
```
POST /upload
```
Upload a PDF document to the server for later ingestion.

**Headers**: 
- `X-API-Key: <key>`
- `Content-Type: multipart/form-data`

**Request**: 
- File: PDF file

**Response**:
```json
{
  "filename": "document.pdf",
  "size": 1024000,
  "status": "uploaded",
  "message": "File uploaded successfully. Run /ingest to process."
}
```

### List Documents
```
GET /documents
```
List all ingested documents with metadata.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "documents": [
    {
      "id": "doc-123",
      "filename": "annual_report.pdf",
      "pages": 45,
      "chunks": 89,
      "ingested_at": "2026-03-10T14:30:00Z",
      "source_type": "pdf"
    },
    ...
  ],
  "total": 15
}
```

---

## Ingestion Endpoints

### Ingest Documents
```
POST /ingest
```
Process PDF documents from the configured directory.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "directory": "data/new_books",
  "use_vision": false
}
```

**Response**:
```json
{
  "status": "completed",
  "processed": 5,
  "failed": 0,
  "total_chunks": 234,
  "processing_time": 45.2
}
```

### Universal Ingest
```
POST /ingest_media
```
Process YouTube, audio, video, or PDFs with vision.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "source": "https://youtube.com/watch?v=abc123",
  "source_type": "youtube"
}
```

**Supported Source Types**:
- `youtube` - YouTube video
- `audio` - Audio file (.mp3, .wav, .m4a)
- `video` - Video file (.mp4, .avi, .mkv)
- `pdf` - PDF file with optional vision mode
- `url` - Generic URL

**Response**:
```json
{
  "status": "completed",
  "source": "https://youtube.com/watch?v=abc123",
  "title": "Video Title",
  "transcription": "Full transcript...",
  "chunks_created": 45,
  "processing_time": 120.5
}
```

---

## Domain Endpoints

### List Domains
```
GET /domains
```
List all configured knowledge domains.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "domains": [
    {
      "id": "domain-123",
      "name": "Finance",
      "description": "Financial analysis and investment",
      "status": "active",
      "sources_count": 15,
      "insights_count": 234
    },
    ...
  ]
}
```

### Request New Domain
```
POST /domains/request
```
Request a new domain to be learned.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "name": "Quantum Computing",
  "description": "Learn quantum computing fundamentals",
  "sources": [
    "https://arxiv.org/list/quant-ph/recent"
  ]
}
```

**Response**:
```json
{
  "id": "domain-456",
  "status": "requested",
  "message": "Domain requested. Add and approve sources to start learning."
}
```

### Get Domain Status
```
GET /domains/{domain_id}/status
```
Get detailed status of a domain.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "id": "domain-123",
  "name": "Finance",
  "status": "learning",
  "progress": {
    "total_sources": 20,
    "learned_sources": 12,
    "insights_extracted": 156,
    "last_updated": "2026-03-12T10:00:00Z"
  }
}
```

### Add Source to Domain
```
POST /domains/{domain_id}/sources
```
Add a new source to a domain for approval.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "source_url": "https://youtube.com/channel/UC...",
  "source_type": "youtube"
}
```

**Response**:
```json
{
  "source_id": "source-789",
  "status": "pending_approval",
  "message": "Source added. Auto-approved if from trusted channel."
}
```

### Approve Source
```
POST /domains/{domain_id}/approve/{source_id}
```
Approve a pending source for ingestion.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "source_id": "source-789",
  "status": "approved",
  "message": "Source approved and queued for learning."
}
```

---

## Conflict Endpoints

### List Conflicts
```
GET /conflicts
```
List all detected conflict clusters across domains.

**Headers**: `X-API-Key: <key>`

**Query Parameters**:
- `domain_id` (optional) - Filter by domain
- `min_confidence` (optional, 0-1) - Minimum confidence

**Response**:
```json
{
  "conflicts": [
    {
      "id": "conflict-123",
      "topic": "AI Regulation",
      "pro_viewpoint": "Needed for accountability",
      "con_viewpoint": "Stifles innovation",
      "confidence": 0.89,
      "domain": "Technology"
    },
    ...
  ]
}
```

### Get Conflict Details
```
GET /conflicts/{conflict_id}
```
Get detailed information about a specific conflict.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "id": "conflict-123",
  "topic": "AI Regulation",
  "pro_viewpoints": [
    {
      "viewpoint": "Framework needed for accountability",
      "source": "TechPolicy Weekly",
      "confidence": 0.92
    }
  ],
  "con_viewpoints": [
    {
      "viewpoint": "Stifles innovation",
      "source": "Innovation First",
      "confidence": 0.88
    }
  ],
  "resolution_suggestion": "Consider a balanced approach..."
}
```

---

## Backup Endpoints

### Create Backup
```
POST /backup
```
Create encrypted backup of vector database, config, metadata, and logs.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "include_logs": true,
  "include_config": true
}
```

**Response**:
```json
{
  "backup_id": "backup-20260313",
  "status": "completed",
  "file": "data/backups/backup-20260313-143000.encrypted",
  "size": 52428800,
  "created_at": "2026-03-13T14:30:00Z"
}
```

---

## Metrics Endpoints

### Get Status
```
GET /status
```
Get system status including model info, device, document count.

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "model": {
    "llm_model": "meta-llama/Meta-Llama-3-8B-Instruct",
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "device": "cuda"
  },
  "documents": {
    "total": 15,
    "chunks": 1234,
    "last_ingestion": "2026-03-10T14:30:00Z"
  },
  "system": {
    "cpu_percent": 45,
    "memory_percent": 62,
    "gpu_available": true
  }
}
```

### Get Config
```
GET /config
```
Get current configuration (sanitized, excludes passwords/API keys).

**Headers**: `X-API-Key: <key>`

**Response**:
```json
{
  "model": {
    "llm_model_name": "meta-llama/Meta-Llama-3-8B-Instruct",
    "llm_temperature": 0.1,
    "embedding_model_name": "sentence-transformers/all-MiniLM-L6-v2"
  },
  "rag": {
    "retrieval_top_k": 5,
    "similarity_threshold": 0.7
  },
  ...
}
```

---

## Settings Endpoints

### Get All Settings
```
GET /settings
```
Get all system settings.

**Headers**: `X-API-Key: <key>`

**Query Parameters**:
- `category` (optional) - Filter by category (model, rag, security, etc.)

**Response**:
```json
{
  "settings": {
    "model": {...},
    "rag": {...},
    "security": {...}
  }
}
```

### Get Specific Setting
```
GET /settings/{category}/{key}
```
Get a specific setting value.

**Headers**: `X-API-Key: <key>`

**Example**: `GET /settings/model/llm_temperature`

**Response**:
```json
{
  "category": "model",
  "key": "llm_temperature",
  "value": 0.1
}
```

### Update Settings
```
PATCH /settings
```
Update one or more settings with validation.

**Headers**: `X-API-Key: <key>`

**Request Body**:
```json
{
  "model.llm_temperature": 0.2,
  "rag.retrieval_top_k": 10
}
```

**Response**:
```json
{
  "status": "updated",
  "updated": ["model.llm_temperature", "rag.retrieval_top_k"],
  "message": "Settings updated. Restart required for some changes."
}
```

---

## WebSocket

### Status Updates
```
WS /ws/status
```
WebSocket for real-time updates.

**Headers**: `X-API-Key: <key>`

**Messages**:
```json
{
  "type": "ingestion_progress",
  "data": {
    "file": "document.pdf",
    "progress": 45,
    "status": "processing"
  }
}
```

---

## Error Responses

### 401 Unauthorized
```json
{
  "detail": "Invalid or missing API key"
}
```

### 404 Not Found
```json
{
  "detail": "Resource not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "query"],
      "msg": "field required",
      "type": "missing"
    }
  ]
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error. Check logs for details."
}
```

---

## Rate Limiting

| Tier | Requests/Minute |
|------|-----------------|
| Free | 30 |
| Premium | 100 |
| Admin | Unlimited |

Rate limit headers are included in responses:
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

---

## API Clients

### Python Example

```python
import requests

API_KEY = "sk-alp-your-key"
BASE_URL = "http://localhost:8000"
headers = {"X-API-Key": API_KEY}

# Chat
response = requests.post(
    f"{BASE_URL}/chat",
    json={"query": "What is this about?"},
    headers=headers
)
print(response.json())

# Upload and ingest
files = {"file": open("document.pdf", "rb")}
response = requests.post(
    f"{BASE_URL}/upload",
    files=files,
    headers=headers
)
```

### JavaScript Example

```javascript
const API_KEY = "sk-alp-your-key";
const BASE_URL = "http://localhost:8000";
const headers = { "X-API-Key": API_KEY };

// Chat
const response = await fetch(`${BASE_URL}/chat`, {
  method: "POST",
  headers: { ...headers, "Content-Type": "application/json" },
  body: JSON.stringify({ query: "What is this about?" })
});
const data = await response.json();
console.log(data);
```

---

## Interactive Documentation

Access the interactive API documentation at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
