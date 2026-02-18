# Week 4 Refactoring Plan: api/app.py

## Current State

| Metric | Value |
|--------|-------|
| Total Lines | 3,258 |
| Endpoints | 25 |
| Pydantic Models | 30 |
| Target | <300 lines per file |

## Endpoint Distribution

| Router | Endpoints | Lines | Priority |
|--------|-----------|-------|----------|
| General | 2 | ~50 | LOW |
| Chat | 3 | ~200 | HIGH |
| Documents | 4 | ~250 | HIGH |
| Ingest | 2 | ~200 | MEDIUM |
| Perspectives | 7 | ~400 | HIGH |
| Backup | 1 | ~100 | LOW |
| Metrics | 2 | ~150 | LOW |
| Settings | 4 | ~200 | MEDIUM |

## Target Structure

```
api/
├── __init__.py
├── app.py                    # ~100 lines - App factory, CORS, middleware
│
├── models/                   # Pydantic request/response models
│   ├── __init__.py
│   ├── chat.py              # ChatRequest, ChatResponse, BatchChatRequest
│   ├── documents.py         # UploadResponse, DocumentsResponse
│   ├── ingest.py            # IngestRequest, UniversalIngestRequest
│   ├── perspectives.py      # PerspectiveChatRequest, DomainRequest
│   └── common.py            # StatusResponse, MetricsResponse
│
├── routers/
│   ├── __init__.py
│   ├── general.py           # root(), health_check() - ~50 lines
│   ├── chat.py              # chat_endpoint, batch_chat - ~200 lines
│   ├── documents.py         # upload, list, stats - ~250 lines
│   ├── ingest.py            # ingest, ingest_media - ~200 lines
│   ├── perspectives.py      # 7 endpoints - ~400 lines
│   ├── backup.py            # create_backup - ~100 lines
│   ├── metrics.py           # status, metrics - ~150 lines
│   └── settings.py          # get/update settings - ~200 lines
│
├── middleware/
│   ├── __init__.py
│   └── auth.py              # API key validation - ~50 lines
│
├── core/
│   ├── __init__.py
│   ├── config.py            # Config loading - ~50 lines
│   ├── dependencies.py      # FastAPI dependencies - ~50 lines
│   └── state.py             # AppState class - ~50 lines
│
└── services/
    ├── __init__.py
    ├── chat_service.py      # Chat logic - ~150 lines
    └── ingest_service.py    # Ingestion logic - ~150 lines
```

## Refactoring Steps

### Step 1: Create Directory Structure

```bash
mkdir -p api/routers api/models api/middleware api/core api/services
touch api/routers/__init__.py api/models/__init__.py
touch api/middleware/__init__.py api/core/__init__.py api/services/__init__.py
```

### Step 2: Extract Models (Day 1)

1. Create `api/models/chat.py`
   - ChatRequest
   - ChatResponse
   - BatchChatRequest
   - BatchChatResponse

2. Create `api/models/documents.py`
   - UploadResponse
   - DocumentsResponse
   - DocumentStatsResponse
   - FailedDocumentsResponse

3. Create `api/models/ingest.py`
   - IngestRequest
   - IngestResponse
   - UniversalIngestRequest
   - UniversalIngestResponse

4. Create `api/models/perspectives.py`
   - PerspectiveChatRequest
   - PerspectiveChatResponse
   - DomainListResponse
   - DomainRequest
   - DomainStatusResponse
   - ConflictListResponse
   - ConflictDetailResponse

5. Create `api/models/common.py`
   - StatusResponse
   - MetricsResponse
   - SettingsCategory
   - SettingsResponse
   - SettingValue

### Step 3: Create Core Modules (Day 1)

1. `api/core/state.py` - AppState class
2. `api/core/dependencies.py` - get_api_key, get_chat_engine
3. `api/core/config.py` - initialize_system

### Step 4: Extract Routers (Day 2-3)

**Order of extraction:**

1. `general.py` - Simplest, no dependencies
2. `metrics.py` - Low complexity
3. `backup.py` - Low complexity
4. `settings.py` - Medium complexity
5. `ingest.py` - Medium complexity
6. `documents.py` - Medium complexity
7. `chat.py` - High complexity
8. `perspectives.py` - High complexity

### Step 5: Update Main App (Day 4)

1. Import all routers
2. Include routers with prefixes
3. Remove old endpoint definitions
4. Update imports

### Step 6: Testing (Day 5)

1. Run existing tests
2. Verify all endpoints work
3. Update imports in test files
4. Add integration tests

## Import Strategy

### Before (in app.py)
```python
class ChatRequest(BaseModel):
    query: str
```

### After (in models/chat.py)
```python
from pydantic import BaseModel

class ChatRequest(BaseModel):
    query: str
```

### In routers/chat.py
```python
from fastapi import APIRouter, Depends
from api.models.chat import ChatRequest, ChatResponse
from api.core.dependencies import get_api_key, get_chat_engine

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, api_key = Depends(get_api_key)):
    ...
```

### In app.py
```python
from api.routers import chat, documents, ingest, perspectives

app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(ingest.router)
app.include_router(perspectives.router)
```

## Dependency Graph

```
app.py
├── routers/
│   ├── chat.py ────────────► models/chat.py
│   │                        ► core/dependencies.py
│   │                        ► services/chat_service.py
│   ├── documents.py ───────► models/documents.py
│   │                        ► services/ingest_service.py
│   ├── ingest.py ──────────► models/ingest.py
│   │                        ► services/ingest_service.py
│   └── perspectives.py ────► models/perspectives.py
│                            ► src/perspective/
├── middleware/
│   └── auth.py ────────────► src/secure_keys.py
└── core/
    ├── state.py
    ├── config.py
    └── dependencies.py
```

## Testing Checklist

- [ ] All 25 endpoints still work
- [ ] API key validation works
- [ ] Rate limiting works
- [ ] CORS configuration preserved
- [ ] OpenAPI documentation correct
- [ ] WebSocket endpoints work
- [ ] Import times acceptable

## Rollback Plan

If issues arise:
1. Revert to original app.py
2. Fix issues in isolation
3. Re-attempt extraction

## Estimated Effort

| Task | Hours |
|------|-------|
| Create directory structure | 0.5 |
| Extract models | 2 |
| Create core modules | 1 |
| Extract routers | 4 |
| Update main app | 1 |
| Testing | 2 |
| Documentation | 0.5 |
| **Total** | **11 hours** |
