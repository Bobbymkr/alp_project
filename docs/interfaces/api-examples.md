# API Integration Examples

This document provides complete examples for integrating with the ALP API.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers
**Related Documents:** [Batch Processing](batch-processing.md), [API Reference](api-reference.md)

---

## Table of Contents

1. [Authentication](#authentication)
2. [Chat Endpoint](#chat-endpoint)
3. [Document Ingestion](#document-ingestion)
4. [System Status](#system-status)
5. [Error Handling](#error-handling)
6. [Best Practices](#best-practices)

---

## Authentication

All API requests require authentication.

### Get API Key

Set the API key in environment:

```bash
export ALP_API_KEY=sk-alp-your-key-here
```

### Include API Key in Requests

**Python:**
```python
headers = {"X-API-Key": "sk-alp-your-key-here"}
```

**JavaScript:**
```javascript
headers = {
    "X-API-Key": "sk-alp-your-key-here",
    "Content-Type": "application/json"
}
```

**cURL:**
```bash
curl -H "X-API-Key: sk-alp-your-key-here" http://localhost:8000/status
```

---

## Chat Endpoint

### Simple Question

**Python:**
```python
import requests

def ask_question(question, api_key, base_url="http://localhost:8000"):
    """
    Ask a question.
    """
    url = f"{base_url}/chat"
    headers = {"X-API-Key": api_key}
    data = {"query": question}

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = ask_question("What is machine learning?", api_key)

print(f"Question: {result['question']}")
print(f"Answer: {result['answer']}")
print(f"Sources: {result['sources']}")
```

**JavaScript:**
```javascript
async function askQuestion(question, apiKey, baseUrl = "http://localhost:8000") {
    const url = `${baseUrl}/chat`;
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ query: question })
    });
    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const result = await askQuestion("What is machine learning?", apiKey);
console.log(`Answer: ${result.answer}`);
```

**cURL:**
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?"}'
```

### Response Format

```json
{
  "question": "What is machine learning?",
  "answer": "Machine learning is a branch of artificial intelligence...",
  "sources": [
    {
      "file": "ml_basics.pdf",
      "page": 3,
      "relevance": 0.92
    },
    {
      "file": "neural_networks.pdf",
      "page": 12,
      "relevance": 0.78
    }
  ],
  "metadata": {
    "chunks_used": 3,
    "retrieval_time": 0.05,
    "generation_time": 1.2
  }
}
```

### Batch Questions

**Python:**
```python
import requests

def ask_batch(questions, api_key, base_url="http://localhost:8000"):
    """
    Ask multiple questions.
    """
    url = f"{base_url}/chat/batch"
    headers = {"X-API-Key": api_key}
    data = {"queries": questions}

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
questions = [
    "What is machine learning?",
    "How does neural network work?",
    "Explain deep learning"
]

result = ask_batch(questions, api_key)

for item in result["results"]:
    print(f"Q: {item['question']}")
    print(f"A: {item['answer']}")
    print("-" * 50)
```

**JavaScript:**
```javascript
async function askBatch(questions, apiKey, baseUrl = "http://localhost:8000") {
    const url = `${baseUrl}/chat/batch`;
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ queries: questions })
    });
    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const questions = ["Q1", "Q2", "Q3"];
const result = await askBatch(questions, apiKey);
console.log(`Processed: ${result.total_queries}`);
```

**cURL:**
```bash
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["Q1", "Q2", "Q3"]}'
```

---

## Document Ingestion

### Ingest Documents

**Python:**
```python
import requests

def ingest_documents(api_key, base_url="http://localhost:8000"):
    """
    Ingest documents from configured directory.
    """
    url = f"{base_url}/ingest"
    headers = {"X-API-Key": api_key}

    response = requests.post(url, headers=headers)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = ingest_documents(api_key)

print(f"Files processed: {result['files_processed']}")
print(f"Chunks created: {result['chunks_created']}")
```

**JavaScript:**
```javascript
async function ingestDocuments(apiKey, baseUrl = "http://localhost:8000") {
    const url = `${baseUrl}/ingest`;
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey
        }
    });
    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const result = await ingestDocuments(apiKey);
console.log(`Chunks: ${result.chunks_created}`);
```

**cURL:**
```bash
curl -X POST "http://localhost:8000/ingest" \
  -H "X-API-Key: sk-alp-your-key-here"
```

### Ingest Media

**Python:**
```python
import requests

def ingest_media(source, api_key, topic=None, base_url="http://localhost:8000"):
    """
    Ingest YouTube video or audio file.
    """
    url = f"{base_url}/ingest_media"
    headers = {"X-API-Key": api_key}
    data = {"source": source}
    if topic:
        data["topic"] = topic

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"

# Ingest YouTube video
result = ingest_media(
    source="https://youtube.com/watch?v=example",
    api_key=api_key,
    topic="Machine Learning"
)

# Ingest audio file
result = ingest_media(
    source="/path/to/audio.mp3",
    api_key=api_key
)

print(f"Status: {result['status']}")
print(f"Chunks: {result['chunks_created']}")
```

**cURL:**
```bash
# Ingest YouTube video
curl -X POST "http://localhost:8000/ingest_media" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"source": "https://youtube.com/watch?v=example", "topic": "ML"}'

# Ingest audio file
curl -X POST "http://localhost:8000/ingest_media" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"source": "/path/to/audio.mp3"}'
```

### Upload PDF

**Python:**
```python
import requests

def upload_pdf(file_path, api_key, base_url    """
    Upload="http://localhost:8000"):
 a PDF file.
    """
    url = f"{base_url}/upload"
    headers = {"": api_key}

    with open(fileX-API-Key        files = {"_path, "rb") as f:
file": f}
        response = requests.post(url, headers=headers, files=files)

    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = upload_pdf("/path/to/document.pdf", api_key)

print(f"Status: {result['status']}")
print(f"Filename: {result['filename']}")
print(f"Size: {result['size_bytes']} bytes")
```

**cURL:**
```bash
curl -X POST "http://localhost:8000/upload" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -F "file=@/path/to/document.pdf"
```

---

## System Status

### Get Status

**Python:**
```python
import requests

def get_status(api_key, base_url="http://localhost:8000"):
    """
    Get system status.
    """
    url = f"{base_url}/status"
    headers = {"X-API-Key": api_key}

    response = requests.get(url, headers=headers)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
status = get_status(api_key)

print(f"Status: {status['status']}")
print(f"Model: {status['model']}")
print(f"Device: {status['device']}")
print(f"Documents: {status['document_count']}")
```

**JavaScript:**
```javascript
async function getStatus(apiKey, baseUrl = "http://localhost:8000") {
    const url = `${baseUrl}/status`;
    const response = await fetch(url, {
        headers: { "X-API-Key": apiKey }
    });
    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const status = await getStatus(apiKey);
console.log(`Status: ${status.status}`);
```

**cURL:**
```bash
curl http://localhost:8000/status \
  -H "X-API-Key: sk-alp-your-key-here"
```

### List Documents

**Python:**
```python
import requests

def list_documents(api_key, base_url="http://localhost:8000"):
    """
    List all ingested documents.
    """
    url = f"{base_url}/documents"
    headers = {"X-API-Key": api_key}

    response = requests.get(url, headers=headers)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = list_documents(api_key)

for doc in result["documents"]:
    print(f"File: {doc['file_name']}")
    print(f"Chunks: {doc['chunk_count']}")
    print(f"Pages: {doc['pages']}")
    print("-" * 30)
```

**cURL:**
```bash
curl http://localhost:8000/documents \
  -H "X-API-Key: sk-alp-your-key-here"
```

### Health Check

**Python:**
```python
import requests

def health_check(base_url="http://localhost:8000"):
    """
    Simple health check (no auth required).
    """
    url = f"{base_url}/health"
    response = requests.get(url)
    return response.json()

# Usage
result = health_check()
print(f"Health: {result['status']}")
```

**cURL:**
```bash
curl http://localhost:8000/health
```

---

## Error Handling

### Error Response Format

```json
{
  "detail": "Error message"
}
```

### Common Error Codes

| Code | Meaning | Solution |
|------|---------|----------|
| 401 | Invalid API key | Check ALP_API_KEY |
| 403 | API key missing | Add X-API-Key header |
| 404 | Endpoint not found | Check URL |
| 429 | Rate limited | Wait and retry |
| 500 | Server error | Check logs |

### Handle Errors (Python)

```python
import requests

def safe_chat(question, api_key):
    """
    Ask question with error handling.
    """
    url = "http://localhost:8000/chat"
    headers = {"X-API-Key": api_key}
    data = {"query": question}

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            return {"error": "Invalid API key"}
        elif response.status_code == 429:
            return {"error": "Rate limited. Try again later."}
        else:
            return {"error": f"HTTP error: {e}"}

    except requests.exceptions.RequestException as e:
        return {"error": f"Request failed: {e}"}

# Usage
result = safe_chat("What is AI?", "sk-alp-your-key-here")
if "error" in result:
    print(f"Error: {result['error']}")
else:
    print(f"Answer: {result['answer']}")
```

### Handle Errors (JavaScript)

```javascript
async function safeAskQuestion(question, apiKey) {
    const url = "http://localhost:8000/chat";
    try {
        const response = await fetch(url, {
            method: "POST",
            headers: {
                "X-API-Key": apiKey,
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ query: question })
        });

        if (!response.ok) {
            if (response.status === 401) {
                return { error: "Invalid API key" };
            } else if (response.status === 429) {
                return { error: "Rate limited" };
            } else {
                return { error: `HTTP ${response.status}` };
            }
        }

        return await response.json();
    } catch (error) {
        return { error: error.message };
    }
}

// Usage
const result = await safeAskQuestion("What is AI?", "sk-alp-your-key-here");
if (result.error) {
    console.log(`Error: ${result.error}`);
} else {
    console.log(`Answer: ${result.answer}`);
}
```

---

## Best Practices

### 1. Reuse Session

```python
import requests

# Create session for connection pooling
session = requests.Session()
session.headers.update({"X-API-Key": "sk-alp-your-key-here"})

# Use session for all requests
response = session.post("http://localhost:8000/chat", json={"query": "Q1"})
response = session.get("http://localhost:8000/status")
```

### 2. Add Delays

```python
import time

def chat_with_delay(question, api_key, delay=1):
    """
    Ask question with delay.
    """
    time.sleep(delay)
    return ask_question(question, api_key)
```

### 3. Retry Logic

```python
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def create_retry_session():
    """
    Create session with retry logic.
    """
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    return session
```

### 4. Logging

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def ask_with_logging(question, api_key):
    """
    Ask with logging.
    """
    logger.info(f"Asking: {question[:50]}...")

    result = ask_question(question, api_key)

    if "error" in result:
        logger.error(f"Error: {result['error']}")
    else:
        logger.info(f"Answer received: {len(result['answer'])} chars")

    return result
```

### 5. Environment Variables

```python
import os

# Get API key from environment
api_key = os.environ.get("ALP_API_KEY")
if not api_key:
    raise ValueError("ALP_API_KEY not set")

# Use in requests
headers = {"X-API-Key": api_key}
```

---

## Related Documents

- [Batch Processing](batch-processing.md) - Batch API usage
- [API Reference](api-reference.md) - Full API documentation
- [Security](security.md) - API key management
- [Performance](performance.md) - Performance tuning
