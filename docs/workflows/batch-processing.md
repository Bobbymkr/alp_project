# Batch Processing Guide

This document explains how to process multiple queries or documents in ALP.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, API Users
**Related Documents:** [API Examples](api-examples.md), [Configuration](performance.md)

---

## Table of Contents

1. [What is Batch Processing](#what-is-batch-processing)
2. [Batch Chat API](#batch-chat-api)
3. [Python Examples](#python-examples)
4. [JavaScript Examples](#javascript-examples)
5. [cURL Examples](#curl-examples)
6. [Rate Limiting](#rate-limiting)
7. [Best Practices](#best-practices)

---

## What is Batch Processing

Batch processing means handling many items at once. Instead of one question at a time, you send many questions together.

**Benefits:**
- Reduces network overhead
- Faster overall processing
- Easier to manage large workloads

**Common use cases:**
- Question answering on many documents
- Processing a list of questions
- Automated testing of chat quality
- Generating responses for FAQ sections

---

## Batch Chat API

The batch chat endpoint processes multiple questions in one request.

### Endpoint

```
POST /chat/batch
```

### Request Format

```json
{
  "queries": ["question 1", "question 2", "question 3"],
  "max_chunks": 5,
  "temperature": 0.1
}
```

### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| queries | array | Yes | - | List of questions |
| max_chunks | integer | No | 3 | Chunks per question |
| temperature | float | No | 0.1 | Response randomness |

### Response Format

```json
{
  "results": [
    {
      "question": "question 1",
      "answer": "answer 1",
      "sources": [...],
      "metadata": {...}
    }
  ],
  "total_queries": 3,
  "successful_queries": 3,
  "processing_time": 5.5
}
```

---

## Python Examples

### Basic Batch Request

```python
import requests

def batch_chat(queries, api_key, base_url="http://localhost:8000"):
    """
    Send multiple questions to the API.

    Args:
        queries: List of questions
        api_key: Your API key
        base_url: API base URL

    Returns:
        Response data
    """
    url = f"{base_url}/chat/batch"
    headers = {"X-API-Key": api_key}
    data = {"queries": queries}

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
questions = [
    "What is machine learning?",
    "How does neural network work?",
    "Explain deep learning"
]

results = batch_chat(questions, api_key)

for result in results["results"]:
    print(f"Q: {result['question']}")
    print(f"A: {result['answer']}")
    print("-" * 50)
```

### Batch with Custom Settings

```python
import requests

def batch_chat_custom(queries, api_key, max_chunks=5, temperature=0.1):
    """
    Send questions with custom settings.
    """
    url = "http://localhost:8000/chat/batch"
    headers = {"X-API-Key": api_key}
    data = {
        "queries": queries,
        "max_chunks": max_chunks,
        "temperature": temperature
    }

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
questions = [
    "What is machine learning?",
    "How does neural network work?"
]

results = batch_chat_custom(
    queries=questions,
    api_key=api_key,
    max_chunks=5,
    temperature=0.1
)

print(f"Processed: {results['total_queries']} questions")
print(f"Successful: {results['successful_queries']}")
print(f"Time: {results['processing_time']:.2f}s")
```

### Processing Large Lists

```python
import requests
import time

def process_large_list(questions, api_key, batch_size=10, delay=1):
    """
    Process a large list of questions in batches.
    """
    all_results = []
    total = len(questions)

    for i in range(0, total, batch_size):
        batch = questions[i:i + batch_size]
        print(f"Processing batch {i // batch_size + 1}")

        try:
            response = requests.post(
                "http://localhost:8000/chat/batch",
                headers={"X-API-Key": api_key},
                json={"queries": batch}
            )

            if response.status_code == 200:
                data = response.json()
                all_results.extend(data["results"])
                print(f"  Success: {data['successful_queries']}/{len(batch)}")
            else:
                print(f"  Failed: {response.status_code}")

        except Exception as e:
            print(f"  Error: {e}")

        # Wait between batches
        time.sleep(delay)

    return all_results

# Usage
api_key = "sk-alp-your-key-here"
questions = [f"Question {i}" for i in range(100)]

results = process_large_list(questions, api_key, batch_size=10)
print(f"Total processed: {len(results)}")
```

### Handling Errors

```python
import requests

def batch_chat_with_retry(queries, api_key, max_retries=3):
    """
    Send questions with retry on failure.
    """
    url = "http://localhost:8000/chat/batch"
    headers = {"X-API-Key": api_key}

    for attempt in range(max_retries):
        try:
            response = requests.post(url, headers=headers, json={"queries": queries})

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                # Rate limited - wait and retry
                print(f"Rate limited, waiting...")
                time.sleep(60)
            else:
                print(f"Error: {response.status_code}")
                break

        except Exception as e:
            print(f"Exception: {e}")
            time.sleep(5)

    return None

# Usage
api_key = "sk-alp-your-key-here"
questions = ["Q1", "Q2", "Q3"]

result = batch_chat_with_retry(questions, api_key)
if result:
    print("Success!")
else:
    print("Failed after retries")
```

---

## JavaScript Examples

### Basic Batch Request

```javascript
async function batchChat(queries, apiKey, baseUrl = "http://localhost:8000") {
    /**
     * Send multiple questions to the API.
     */
    const url = `${baseUrl}/chat/batch`;
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ queries })
    });

    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const questions = [
    "What is machine learning?",
    "How does neural network work?"
];

const results = await batchChat(questions, apiKey);

results.results.forEach(result => {
    console.log(`Q: ${result.question}`);
    console.log(`A: ${result.answer}`);
    console.log("---");
});
```

### Batch with Custom Settings

```javascript
async function batchChatCustom(queries, apiKey, options = {}) {
    /**
     * Send questions with custom settings.
     */
    const url = "http://localhost:8000/chat/batch";
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            queries,
            max_chunks: options.maxChunks || 3,
            temperature: options.temperature || 0.1
        })
    });

    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const questions = ["Q1", "Q2", "Q3"];

const results = await batchChatCustom(questions, apiKey, {
    maxChunks: 5,
    temperature: 0.1
});

console.log(`Processed: ${results.total_queries}`);
console.log(`Time: ${results.processing_time}s`);
```

### Processing Large Lists

```javascript
async function processLargeList(questions, apiKey, batchSize = 10) {
    /**
     * Process a large list of questions in batches.
     */
    const allResults = [];
    const total = questions.length;

    for (let i = 0; i < total; i += batchSize) {
        const batch = questions.slice(i, i + batchSize);
        const batchNum = Math.floor(i / batchSize) + 1;
        console.log(`Processing batch ${batchNum}`);

        try {
            const response = await fetch("http://localhost:8000/chat/batch", {
                method: "POST",
                headers: {
                    "X-API-Key": apiKey,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ queries: batch })
            });

            if (response.ok) {
                const data = await response.json();
                allResults.push(...data.results);
                console.log(`  Success: ${data.successful_queries}/${batch.length}`);
            } else {
                console.log(`  Failed: ${response.status}`);
            }
        } catch (error) {
            console.log(`  Error: ${error.message}`);
        }

        // Wait between batches
        await new Promise(r => setTimeout(r, 1000));
    }

    return allResults;
}

// Usage
const apiKey = "sk-alp-your-key-here";
const questions = Array.from({ length: 100 }, (_, i) => `Question ${i}`);

const results = await processLargeList(questions, apiKey, 10);
console.log(`Total processed: ${results.length}`);
```

---

## cURL Examples

### Basic Request

```bash
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["Q1", "Q2", "Q3"]}'
```

### With Custom Settings

```bash
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{
    "queries": ["Q1", "Q2", "Q3"],
    "max_chunks": 5,
    "temperature": 0.1
  }'
```

### Save Response to File

```bash
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["Q1", "Q2"]}' \
  -o response.json
```

### Multiple Batches from File

```bash
# questions.json
# {
#   "questions": ["Q1", "Q2", "Q3", "Q4", "Q5"]
# }

# First batch
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["Q1", "Q2", "Q3"]}'

# Second batch
curl -X POST "http://localhost:8000/chat/batch" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["Q4", "Q5"]}'
```

---

## Rate Limiting

The batch endpoint has rate limits.

| Limit | Value |
|-------|-------|
| Requests per minute | 20 |
| Max queries per request | 50 |
| Max total chunks per request | 250 |

### Checking Rate Limit Headers

```python
import requests

response = requests.post(
    "http://localhost:8000/chat/batch",
    headers={"X-API-Key": api_key},
    json={"queries": questions}
)

# Check rate limit headers
print(response.headers.get("X-RateLimit-Limit"))
print(response.headers.get("X-RateLimit-Remaining"))
print(response.headers.get("X-RateLimit-Reset"))
```

### Handling Rate Limits

```python
import time

def batch_with_rate_limit(questions, api_key, delay=3):
    """
    Process questions with rate limiting.
    """
    results = []
    batch_size = 10

    for i in range(0, len(questions), batch_size):
        batch = questions[i:i + batch_size]

        response = requests.post(
            "http://localhost:8000/chat/batch",
            headers={"X-API-Key": api_key},
            json={"queries": batch}
        )

        if response.status_code == 429:
            # Rate limited
            print("Rate limited, waiting...")
            time.sleep(60)
            # Retry this batch
            continue

        if response.ok:
            results.extend(response.json()["results"])

        # Wait between batches
        time.sleep(delay)

    return results
```

---

## Best Practices

### 1. Batch Size

Use batch sizes of 5 to 10 questions. This balances speed and reliability.

```python
# Good
batch_size = 10

# Also acceptable
batch_size = 5
```

### 2. Error Handling

Always handle errors gracefully.

```python
try:
    response = requests.post(url, json=data)
    response.raise_for_status()
except requests.exceptions.RequestException as e:
    print(f"Request failed: {e}")
    # Handle error
```

### 3. Retry Logic

Implement retry logic for transient failures.

```python
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
retry = Retry(total=3, backoff_factor=1)
adapter = HTTPAdapter(max_retries=retry)
session.mount("http://", adapter)

response = session.post(url, json=data)
```

### 4. Progress Tracking

Track progress for large jobs.

```python
def process_with_progress(questions, api_key):
    total = len(questions)
    batch_size = 10

    for i in range(0, total, batch_size):
        batch = questions[i:i + batch_size]
        progress = (i + len(batch)) / total * 100

        print(f"Progress: {progress:.1f}%")

        # Process batch
        ...
```

### 5. Memory Management

For very large lists, process in smaller chunks.

```python
def process_large_list(questions, api_key):
    batch_size = 5
    results = []

    for i in range(0, len(questions), batch_size):
        batch = questions[i:i + batch_size]
        result = process_batch(batch, api_key)
        results.extend(result)

        # Clear memory
        del result
        import gc
        gc.collect()

    return results
```

### 6. Logging

Log important events.

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_batch(batch, api_key):
    logger.info(f"Processing batch of {len(batch)} questions")

    try:
        result = batch_chat(batch, api_key)
        logger.info(f"Success: {result['successful_queries']}")
        return result["results"]
    except Exception as e:
        logger.error(f"Batch failed: {e}")
        return []
```

---

## Troubleshooting

### Issue: Request Times Out

**Problem:** Batch request times out.

**Solutions:**

1. Reduce batch size:
```python
batch_size = 5  # Smaller than before
```

2. Reduce max_chunks:
```python
max_chunks = 2  # Fewer chunks per question
```

3. Check system resources:
```python
from src.analytics import get_system_health
health = get_system_health("config.yaml", logger)
print(health)
```

### Issue: Partial Failures

**Problem:** Some questions fail, others succeed.

**Solutions:**

1. Check error details in response:
```json
{
  "results": [
    {"question": "Q1", "answer": "A1", ...},
    {"question": "Q2", "error": "Error message", ...}
  ]
}
```

2. Retry failed questions:
```python
failed = [r for r in results if "error" in r.get("metadata", {})]
retry_questions = [r["question"] for r in failed]
results.extend(batch_chat(retry_questions, api_key))
```

### Issue: Rate Limited Often

**Problem:** Too many 429 responses.

**Solutions:**

1. Increase delay between batches:
```python
delay = 5  # Wait 5 seconds between batches
```

2. Reduce batch size:
```python
batch_size = 5
```

3. Contact administrator about rate limit increase.

---

## Related Documents

- [API Examples](api-examples.md) - Complete API examples
- [API Documentation](../interfaces/api-reference.md) - REST API reference
- [Configuration](performance.md) - Performance tuning
- [Security](security.md) - API security settings
