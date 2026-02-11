# API Reference

Complete reference for the ALP REST API.

## Base URL

```
http://localhost:8000
```

## Authentication

All endpoints except `/health` and `/docs` require authentication.

**Header:**
```
X-API-Key: your-api-key
```

## Endpoints

### GET /health

Health check endpoint.

**Auth:** None

**Response:**
```json
{
  "status": "healthy",
  "version": "4.0.0",
  "timestamp": "2026-01-12T10:30:00Z"
}
```

### POST /chat

Ask a question and get an answer.

**Auth:** Required

**Request:**
```json
{
  "question": "What is machine learning?",
  "conversation_history": [],
  "filter": {}
}
```

**Response:**
```json
{
  "answer": "Machine learning is...",
  "sources": [
    {
      "file": "ai_textbook.pdf",
      "page": 42,
      "similarity": 0.95
    }
  ],
  "chunks_used": 5,
  "processing_time": 2.3,
  "success": true
}
```

### POST /chat/batch

Process multiple chat queries in parallel.

**Auth:** Required

**Rate Limit:** 20 requests/minute (reduced for batch operations)

**Request:**
```json
{
  "queries": [
    "What is machine learning?",
    "How does deep learning work?",
    "What are neural networks?"
  ],
  "max_chunks": 3,
  "temperature": 0.7
}
```

**Response:**
```json
{
  "results": [
    {
      "question": "What is machine learning?",
      "answer": "Machine learning is...",
      "sources": [
        {
          "file": "ai_textbook.pdf",
          "page": 42,
          "similarity": 0.95
        }
      ],
      "metadata": {
        "chunks_used": 3,
        "retrieval_time": 0.8,
        "generation_time": 2.5
      }
    },
    {
      "question": "How does deep learning work?",
      "answer": "Deep learning works by...",
      "sources": [
        {
          "file": "deep_learning.pdf",
          "page": 15,
          "similarity": 0.88
        }
      ],
      "metadata": {
        "chunks_used": 2,
        "retrieval_time": 0.6,
        "generation_time": 3.2
      }
    }
  ],
  "total_queries": 3,
  "successful_queries": 2,
  "processing_time": 4.1
}
```

### POST /upload

Upload a PDF file.

**Auth:** Required

**Request:**
```bash
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: your-key" \
  -F "file=@document.pdf"
```

**Response:**
```json
{
  "success": true,
  "file_hash": "abc123...",
  "chunks_created": 45,
  "message": "Document processed successfully"
}
```

### GET /documents

List all ingested documents.

**Auth:** Required

**Response:**
```json
{
  "documents": [
    {
      "file_hash": "abc123...",
      "source_file": "document.pdf",
      "chunks": 45,
      "processed_at": "2026-01-12T10:30:00Z"
    }
  ],
  "total": 150
}
```

### GET /metrics

System performance metrics.

**Auth:** Required

**Response:**
```json
{
  "total_documents": 150,
  "total_chunks": 45000,
  "storage_used_mb": 2048,
  "api_requests_today": 342,
  "average_response_time_ms": 2450,
  "system_health": "healthy"
}
```

### POST /backup

Create encrypted backup.

**Auth:** Required

**Request:**
```json
{
  "password": "backup-password",
  "backup_path": "./backups"
}
```

**Response:**
```json
{
  "success": true,
  "backup_file": "./backups/alp_backup_20260112_143022.zip",
  "size_mb": 2400
}
```

### POST /ingest_media

Ingest YouTube, audio, or video.

**Auth:** Required

**Request (YouTube):**
```json
{
  "url": "https://youtube.com/watch?v=VIDEO_ID",
  "source_type": "youtube",
  "language": "en"
}
```

**Request (Audio):**
```bash
curl -X POST http://localhost:8000/ingest_media \
  -H "X-API-Key: your-key" \
  -F "file=@recording.mp3" \
  -F "source_type=audio"
```

**Response:**
```json
{
  "success": true,
  "segments": 12,
  "duration_seconds": 1800,
  "chunks_created": 85
}
```

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Invalid request format"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid API key"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error",
  "error_id": "err_abc123"
}
```

## Rate Limits

Default limits:
- 100 requests per minute per API key
- 10 concurrent requests
- 20 requests/minute for /chat/batch endpoint

**Headers (if slowapi enabled):**
- `X-RateLimit-Limit` - Total requests allowed per minute
- `X-RateLimit-Remaining` - Requests remaining
- `X-RateLimit-Reset` - Time when limits reset (Unix timestamp)

## SDK Examples

### Python

```python
import requests

class ALPClient:
    def __init__(self, api_key, base_url="http://localhost:8000"):
        self.api_key = api_key
        self.base_url = base_url
    
    def chat(self, question):
        response = requests.post(
            f"{self.base_url}/chat",
            headers={"X-API-Key": self.api_key},
            json={"question": question}
        )
        return response.json()
    
    def batch_chat(self, queries, max_chunks=3, temperature=0.7):
        response = requests.post(
            f"{self.base_url}/chat/batch",
            headers={"X-API-Key": self.api_key},
            json={
                "queries": queries,
                "max_chunks": max_chunks,
                "temperature": temperature
            }
        )
        return response.json()

# Usage example
client = ALPClient("your-api-key")
results = client.batch_chat([
    "What is machine learning?",
    "How does deep learning work?"
])
print(f"Processed {results['successful_queries']} out of {results['total_queries']} queries in {results['processing_time']:.1f} seconds")
```

### JavaScript

```javascript
class ALPClient {
    constructor(apiKey, baseUrl = 'http://localhost:8000') {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
    }
    
    async chat(question) {
        const response = await fetch(`${this.baseUrl}/chat`, {
            method: 'POST',
            headers: {
                'X-API-Key': this.apiKey,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question })
        });
        return await response.json();
    }
    
    async batchChat(queries, maxChunks = 3, temperature = 0.7) {
        const response = await fetch(`${this.baseUrl}/chat/batch`, {
            method: 'POST',
            headers: {
                'X-API-Key': this.apiKey,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                queries,
                max_chunks: maxChunks,
                temperature
            })
        });
        return await response.json();
    }
}

// Usage example
const client = new ALPClient('your-api-key');
const results = await client.batchChat([
    "What is machine learning?",
    "How does deep learning work?"
]);
console.log(`Processed ${results.successful_queries} out of ${results.total_queries} queries in ${results.processing_time} seconds`);
```

## Testing

Test with Swagger UI: http://localhost:8000/docs
