# API Quick Start

Get the ALP REST API running in 5 minutes.

## What is the API?

The ALP API is a RESTful HTTP interface that lets you:
- Query your knowledge base programmatically
- Ingest documents via HTTP requests
- Integrate ALP into applications
- Build custom interfaces

**Best for:**
- Application integrations
- Automated workflows
- Custom frontends
- Multi-user setups

## 5-Minute Quick Start

### Minute 1: Start the API Server

```bash
# Method 1: Direct
python api/app.py

# Method 2: Using uvicorn (recommended)
uvicorn api.app:app --host 0.0.0.0 --port 8000

# Method 3: With auto-reload (development)
uvicorn api.app:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Minute 2: Test Health Endpoint

```bash
# Check if API is running
curl http://localhost:8000/health

# Expected response:
{"status":"healthy","version":"4.0.0","timestamp":"2026-01-12T10:30:00Z"}
```

### Minute 3: Set API Key

Edit `config.yaml`:
```yaml
api:
  api_key: "sk-alp-your-secure-key-here"
```

Or set environment variable:
```bash
export ALP_API_KEY="sk-alp-your-secure-key-here"
```

### Minute 4: Make Your First Request

```bash
# Ask a question
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: sk-alp-your-secure-key-here" \
  -d '{"question": "What is machine learning?"}'
```

Expected response:
```json
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {"file": "ai_textbook.pdf", "page": 42, "similarity": 0.95}
  ],
  "chunks_used": 5,
  "processing_time": 2.3
}
```

### Minute 5: Browse API Documentation

Open in browser:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Quick API Reference

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/health` | GET | No | Health check |
| `/chat` | POST | Yes | Ask questions |
| `/ingest` | POST | Yes | Process documents |
| `/upload` | POST | Yes | Upload PDF files |
| `/documents` | GET | Yes | List documents |
| `/metrics` | GET | Yes | System metrics |
| `/backup` | POST | Yes | Create backup |

## Authentication

All protected endpoints require the `X-API-Key` header:

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/chat
```

**Never commit your API key to version control!**

## Common Operations

### Chat with Knowledge Base

```bash
curl -X POST http://localhost:8000/chat \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"question": "Your question here"}'
```

### Upload PDF

```bash
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: your-key" \
  -F "file=@/path/to/document.pdf"
```

### Ingest YouTube Video

```bash
curl -X POST http://localhost:8000/ingest_media \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://youtube.com/watch?v=...",
    "source_type": "youtube"
  }'
```

### List Documents

```bash
curl http://localhost:8000/documents \
  -H "X-API-Key: your-key"
```

## Python Client Example

```python
import requests

class ALPClient:
    def __init__(self, api_key, base_url="http://localhost:8000"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "X-API-Key": api_key,
            "Content-Type": "application/json"
        }
    
    def chat(self, question):
        response = requests.post(
            f"{self.base_url}/chat",
            headers=self.headers,
            json={"question": question}
        )
        return response.json()
    
    def upload(self, file_path):
        with open(file_path, "rb") as f:
            response = requests.post(
                f"{self.base_url}/upload",
                headers={"X-API-Key": self.api_key},
                files={"file": f}
            )
        return response.json()

# Usage
client = ALPClient("your-api-key")
result = client.chat("What is AI?")
print(result["answer"])
```

## JavaScript Client Example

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
}

// Usage
const client = new ALPClient('your-api-key');
client.chat('What is AI?').then(result => {
    console.log(result.answer);
});
```

## Next Steps

👉 [API Complete Reference](api-reference.md) - All endpoints documented
👉 [API Examples](api-examples.md) - More integration examples
👉 [CLI Scripting](cli-scripting.md) - Combine CLI and API
