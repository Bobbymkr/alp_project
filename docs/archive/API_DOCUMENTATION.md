# ALP Backend API Documentation

## Overview

This document describes the new backend API endpoints added to support the unified frontend with real-time features.

## New Endpoints

### 1. Settings Management

#### GET /settings
Retrieve all system settings organized by category.

**Authentication:** Required (X-API-Key header)

**Query Parameters:**
- `category` (optional): Filter by category (model, rag, text_processing, features, ui, security)

**Response:**
```json
{
  "settings": {
    "model": {
      "model_name": "llama3",
      "temperature": 0.1,
      "max_tokens": 512,
      "embedding_model": "all-MiniLM-L6-v2",
      "embedding_device": "cpu"
    },
    "rag": {
      "top_k": 5,
      "similarity_threshold": 0.7,
      "citations_enabled": true,
      "anti_hallucination": true
    },
    "text_processing": {
      "chunk_size": 512,
      "chunk_overlap": 50,
      "separators": ["\n\n", "\n", " ", ""]
    },
    "features": {
      "vision_enabled": false,
      "audio_enabled": false,
      "auto_pilot": true,
      "hierarchical_retrieval": false
    },
    "ui": {
      "theme": "auto",
      "font_size": "medium",
      "sidebar_collapsed": false
    },
    "security": {
      "max_login_attempts": 3,
      "lockout_duration_seconds": 300,
      "backup_encryption_enabled": true
    }
  },
  "timestamp": "2026-02-12T10:30:00Z"
}
```

#### GET /settings/{category}/{key}
Retrieve a specific setting value.

**Example:** `GET /settings/model/temperature`

**Response:**
```json
{
  "key": "temperature",
  "value": 0.1,
  "category": "model",
  "timestamp": "2026-02-12T10:30:00Z"
}
```

#### PATCH /settings
Update multiple settings with validation.

**Request Body:**
```json
{
  "changes": [
    {
      "key": "temperature",
      "value": 0.2,
      "category": "model"
    },
    {
      "key": "top_k",
      "value": 10,
      "category": "rag"
    }
  ]
}
```

**Response:**
```json
{
  "status": "success",
  "updated": ["model.temperature", "rag.top_k"],
  "errors": [],
  "timestamp": "2026-02-12T10:30:00Z"
}
```

**Validation Rules:**
- `temperature`: float, 0.0 to 1.0
- `max_tokens`: int, 1 to 4096
- `top_k`: int, 1 to 20
- `similarity_threshold`: float, 0.0 to 1.0
- `chunk_size`: int, 100 to 2000
- `embedding_device`: enum ["cuda", "cpu", "auto"]
- `theme`: enum ["auto", "morning", "afternoon", "evening", "night"]

---

### 2. Statistics Endpoints

#### GET /stats/documents
Get document processing statistics.

**Response:**
```json
{
  "count": 42,
  "total_size_mb": 156.7,
  "last_added": "2026-02-12T10:30:00Z",
  "categories": {
    ".pdf": 35,
    ".txt": 5,
    ".docx": 2
  }
}
```

#### GET /stats/failed
Get failed document processing information.

**Response:**
```json
{
  "count": 3,
  "failed_documents": [
    {
      "timestamp": "2026-02-12T10:30:00Z",
      "filename": "corrupted.pdf",
      "error": "PDF parsing failed: invalid structure"
    }
  ],
  "last_failed": "2026-02-12T10:30:00Z"
}
```

---

### 3. WebSocket Endpoint

#### WS /ws/status
Real-time WebSocket connection for live updates.

**Connection URL:**
```
ws://localhost:8000/ws/status?api_key=YOUR_API_KEY&device_id=DEVICE_ID&last_seq=0
```

**Query Parameters:**
- `api_key` (required): Your API key
- `device_id` (optional): Client device identifier
- `last_seq` (optional): Last received sequence number for reconnection

**Protocol:**

1. **Client → Server (Subscribe):**
```json
{
  "type": "subscribe",
  "categories": ["status", "settings", "documents"]
}
```

2. **Server → Client (Status Update):**
```json
{
  "type": "status",
  "seq": 1,
  "payload": {
    "online": true,
    "documentCount": 42,
    "processing": false,
    "failedDocuments": 0,
    "pilotConfidence": "high"
  },
  "timestamp": "2026-02-12T10:30:00Z"
}
```

3. **Server → Client (Settings Sync):**
```json
{
  "type": "settings_sync",
  "seq": 2,
  "payload": {
    "key": "temperature",
    "value": 0.2,
    "category": "model",
    "deviceId": "device-123"
  },
  "timestamp": "2026-02-12T10:30:00Z"
}
```

4. **Server → Client (Heartbeat Ping):**
```json
{
  "type": "ping",
  "timestamp": "2026-02-12T10:30:00Z"
}
```

5. **Client → Server (Heartbeat Pong):**
```json
{
  "type": "pong",
  "timestamp": "2026-02-12T10:30:00Z"
}
```

**Features:**
- Sequence number-based message ordering
- Automatic retransmission requests
- Heartbeat every 30 seconds
- Multi-device synchronization
- Connection state tracking

---

## Authentication

All endpoints (except `/health`) require authentication via the `X-API-Key` header:

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/settings
```

For WebSocket, include the API key as a query parameter:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/status?api_key=your-api-key');
```

---

## Error Handling

### HTTP Status Codes

- `200`: Success
- `400`: Bad Request (validation error)
- `401`: Unauthorized (invalid or missing API key)
- `404`: Not Found (category or setting not found)
- `500`: Internal Server Error

### Error Response Format

```json
{
  "detail": "Error message description"
}
```

### WebSocket Error Codes

- `4001`: Invalid API key
- `1011`: Server error

---

## Settings Validation

The following validation rules are enforced:

### Model Settings
- `model_name`: string (required)
- `temperature`: float, 0.0 to 1.0
- `max_tokens`: int, 1 to 4096
- `embedding_model`: string
- `embedding_device`: enum ["cuda", "cpu", "auto"]

### RAG Settings
- `top_k`: int, 1 to 20
- `similarity_threshold`: float, 0.0 to 1.0
- `citations_enabled`: boolean
- `anti_hallucination`: boolean

### Text Processing Settings
- `chunk_size`: int, 100 to 2000
- `chunk_overlap`: int, 0 to 500
- `separators`: array of strings

### Feature Settings
- `vision_enabled`: boolean
- `audio_enabled`: boolean
- `auto_pilot`: boolean
- `hierarchical_retrieval`: boolean

### UI Settings
- `theme`: enum ["auto", "morning", "afternoon", "evening", "night"]
- `font_size`: enum ["small", "medium", "large"]
- `sidebar_collapsed`: boolean

### Security Settings
- `max_login_attempts`: int, 1 to 10
- `lockout_duration_seconds`: int, 60 to 3600
- `backup_encryption_enabled`: boolean

---

## Example Usage

### Get Settings
```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/settings
```

### Update Settings
```bash
curl -X PATCH \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "changes": [
      {"key": "temperature", "value": 0.3, "category": "model"}
    ]
  }' \
  http://localhost:8000/settings
```

### WebSocket Connection (JavaScript)
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/status?api_key=your-api-key');

ws.onopen = () => {
  console.log('Connected');
  ws.send(JSON.stringify({
    type: 'subscribe',
    categories: ['status', 'settings']
  }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
  
  if (message.type === 'ping') {
    ws.send(JSON.stringify({ type: 'pong' }));
  }
};
```

---

## Architecture

### Settings Storage
- Settings are loaded from `config.yaml` on startup
- In-memory cache for fast access
- Updates are persisted back to config
- All connected WebSocket clients receive updates

### WebSocket Architecture
- Single WebSocket endpoint for all real-time features
- Sequence numbers ensure message ordering
- Automatic reconnection with exponential backoff
- Heartbeat mechanism detects stale connections
- Cross-device synchronization via broadcast

### Statistics
- Document stats from filesystem and ChromaDB
- Failed document tracking via log file
- Real-time updates via WebSocket

---

## Security Considerations

1. **API Key Authentication:** All sensitive endpoints require valid API key
2. **Input Validation:** All settings validated against schema
3. **Range Validation:** Numeric values checked against min/max bounds
4. **Type Safety:** Pydantic models enforce type correctness
5. **WebSocket Security:** API key validated during handshake

---

## Performance

- Settings cached in memory for fast reads
- Batch updates supported (multiple changes in one request)
- WebSocket broadcasts efficiently to all connected clients
- Statistics computed on-demand with caching

---

## Future Enhancements

1. **Settings History:** Track changes over time
2. **User Profiles:** Per-user settings storage
3. **Advanced Stats:** Time-series analytics
4. **WebSocket Compression:** Binary message encoding
5. **Presence API:** Show active devices/users

---

## Testing

Run the API tests:
```bash
cd frontend-v2
npm test
```

Or test endpoints manually:
```bash
# Start the server
python api/app.py

# Test settings endpoint
curl http://localhost:8000/settings \
  -H "X-API-Key: your-api-key"
```
