# 06 - API Integration

## What is API Integration?

API integration means talking to the backend server. The frontend sends requests. The backend sends responses.

## API Client

Location: `frontend-v2/src/core/api/client.ts`

The APIClient handles all communication with the backend.

### Creating an API Client

```typescript
import { createAPIClient } from '../core/api/client.js';

const client = createAPIClient({
  baseUrl: 'http://localhost:8000',
  apiKey: 'your-api-key'
});
```

### Available Methods

| Method | Purpose | Returns |
|--------|---------|---------|
| `checkStatus()` | Check if backend is online | SystemStatus |
| `sendMessage(query, context?)` | Send chat message | Answer and sources |
| `sendMessageStream(query)` | Stream response | AsyncGenerator |
| `uploadFile(file, onProgress?)` | Upload document | File info |
| `ingestMedia(request)` | Process YouTube/audio | Processing result |
| `listDocuments()` | Get all documents | Document list |

## Making API Calls

### Basic Request

```typescript
// Check backend status
const status = await client.checkStatus();
console.log(status);  // { status: 'online', version: '0.5.0' }
```

### Sending a Message

```typescript
// Send question to AI
const response = await client.sendMessage('What is RAG?', {
  conversationId: 'abc123'
});

console.log(response.answer);     // AI's answer
console.log(response.sources);    // Source documents
```

### Uploading a File

```typescript
// Upload PDF
const fileInput = document.getElementById('file-input');
const file = fileInput.files[0];

const result = await client.uploadFile(file, (progress) => {
  console.log(`Uploaded: ${progress.percentage}%`);
});

console.log(result.file_path);  // Where file was saved
```

### Streaming Response

```typescript
// Get response word by word
const stream = client.sendMessageStream('Tell me a story');

for await (const chunk of stream) {
  console.log(chunk);  // Print each word
  // Update UI with partial response
}
```

## Error Handling

### Error Types

The API client throws specific error types:

| Error | When It Happens | How to Handle |
|-------|----------------|---------------|
| `APIError` | Backend returns error | Show error message |
| `NetworkError` | Cannot connect | Check connection |
| `TimeoutError` | Request takes too long | Retry or cancel |

### Try-Catch Pattern

```typescript
import { APIError, NetworkError, TimeoutError } from '../core/api/client.js';

try {
  const response = await client.sendMessage('Hello');
  displayResponse(response);
} catch (error) {
  if (error instanceof APIError) {
    // Backend returned error
    showError(`Server error: ${error.message}`);
  } else if (error instanceof NetworkError) {
    // Cannot reach backend
    showError('Cannot connect to server. Check your connection.');
  } else if (error instanceof TimeoutError) {
    // Request timeout
    showError('Request timed out. Please try again.');
  } else {
    // Unknown error
    showError('An unexpected error occurred');
    console.error(error);
  }
}
```

### Retry Logic

The client has built-in retry:

```typescript
const client = createAPIClient({
  baseUrl: 'http://localhost:8000',
  retryAttempts: 3,      // Try 3 times
  retryDelay: 1000       // Wait 1 second between tries
});
```

## Request Cancellation

Cancel requests that are no longer needed.

```typescript
// Create abort controller
const controller = new AbortController();

// Pass signal to request
const promise = client.sendMessage('Long question', {
  signal: controller.signal
});

// Cancel after 5 seconds
setTimeout(() => {
  controller.abort();
}, 5000);

try {
  const response = await promise;
} catch (error) {
  if (error.name === 'AbortError') {
    console.log('Request was cancelled');
  }
}
```

## Current Status: Backend Connection Working

### Status Update (February 2026)

The v2.0.0 frontend now connects successfully to the backend API. Both the UI and API communication are fully functional.

### Verification Steps

To confirm the API connection is working:

1. Start the backend: `python api/app.py`
2. Start the frontend: `cd frontend-v2 && npm run dev`
3. Open browser console (F12)
4. Check for successful API calls in the Network tab
5. Verify no CORS errors appear

All connection issues have been resolved as of February 2026.

### Testing API Connection

**Step 1: Check Backend is Running**
```bash
# In terminal
curl http://localhost:8000/status

# Should return: {"status": "ok"}
```

**Step 2: Verify CORS Configuration**
```bash
# Check if CORS is configured
curl -I http://localhost:8000/status

# Look for: Access-Control-Allow-Origin: *
```

**Step 3: Test via Frontend**
```
Open http://localhost:5173
Open browser DevTools (F12)
Navigate to Network tab
Perform an action (send message, upload file)
Verify requests show status 200
```

### Troubleshooting

If you experience connection issues:

1. Verify the backend is running on port 8000
2. Check the API_URL configuration in .env file
3. Ensure CORS is properly configured
4. Check browser console for error messages

Note: These steps are for troubleshooting only. The connection works correctly in normal operation.

## API Endpoints Reference

### GET /status
Check if backend is running.

Response:
```json
{
  "status": "online",
  "version": "0.5.0"
}
```

### POST /api/chat
Send a message and get AI response.

Request:
```json
{
  "query": "What is RAG?",
  "context": {
    "conversationId": "abc123"
  }
}
```

Response:
```json
{
  "answer": "RAG stands for Retrieval-Augmented Generation...",
  "sources": [
    {
      "document_id": "doc1",
      "content": "RAG is a technique...",
      "score": 0.95
    }
  ]
}
```

### POST /api/chat/stream
Stream response word by word.

Request:
```json
{
  "query": "Tell me a story"
}
```

Response: Stream of text chunks

### POST /api/upload
Upload a document file.

Request: FormData with file

Response:
```json
{
  "file_path": "/documents/uploaded.pdf",
  "status": "success"
}
```

### POST /api/ingest/youtube
Process YouTube video.

Request:
```json
{
  "url": "https://youtube.com/watch?v=..."
}
```

Response:
```json
{
  "status": "processing",
  "job_id": "job123"
}
```

### GET /api/documents
List all uploaded documents.

Response:
```json
{
  "documents": [
    {
      "id": "doc1",
      "name": "document.pdf",
      "uploaded_at": "2026-02-09T10:00:00Z"
    }
  ],
  "total_count": 1
}
```

## Best Practices

### Do

- Always handle errors
- Use TypeScript types
- Cancel unused requests
- Show loading states
- Retry failed requests
- Log errors for debugging

### Do Not

- Ignore errors
- Make requests without cancellation
- Hardcode API URLs
- Forget to check response status
- Make too many concurrent requests

## Next Steps

Learn more about:
- **04_STATE_MANAGEMENT.md** - Handle API data in state
- **07_DEVELOPMENT_WORKFLOW.md** - Testing API calls

---

**Last Updated:** 2026-02-10
**Document Version:** 1.1
