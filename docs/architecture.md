# ALP Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (TypeScript)                      │
│                    frontend-v2/src/main.ts                       │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Layer (FastAPI)                         │
│                         api/app.py                               │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐               │
│  │   Routers   │ │ Middleware  │ │   Services  │               │
│  │  /chat      │ │   Auth      │ │  ChatService│               │
│  │  /ingest    │ │ RateLimit   │ │ IngestService│              │
│  │  /documents │ │ Logging     │ │              │               │
│  └─────────────┘ └─────────────┘ └─────────────┘               │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Core Layer (Python)                         │
│                           src/                                   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐               │
│  │   Chat      │ │   Ingest    │ │  Security   │               │
│  │  Engine     │ │  Pipeline   │ │  Manager    │               │
│  │  (RAG)      │ │             │ │             │               │
│  └─────────────┘ └─────────────┘ └─────────────┘               │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐               │
│  │ Perspective │ │  Analytics  │ │   Audit     │               │
│  │  Extractor  │ │   Engine    │ │   Checker   │               │
│  └─────────────┘ └─────────────┘ └─────────────┘               │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                  │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐               │
│  │  ChromaDB   │ │  Documents  │ │   Logs      │               │
│  │  (Vectors)  │ │   (PDFs)    │ │  (Audit)    │               │
│  └─────────────┘ └─────────────┘ └─────────────┘               │
└─────────────────────────────────────────────────────────────────┘
```

## Module Overview

### API Layer (`api/`)

| Module | Lines | Purpose |
|--------|-------|---------|
| `app.py` | 3,258 | Main FastAPI application - **NEEDS REFACTORING** |
| `security.py` | 429 | Security middleware, rate limiting |
| `settings_validation.py` | - | Settings validation |
| `migration_routes.py` | - | Database migration endpoints |

### Core Layer (`src/`)

| Module | Lines | Purpose |
|--------|-------|---------|
| `chat.py` | 1,605 | RAG chat engine, context retrieval |
| `business_logic.py` | 1,307 | Main business operations |
| `analytics.py` | 955 | System analytics, health monitoring |
| `audit.py` | 916 | Consistency checking, truth validation |
| `security.py` | 893 | Authentication, password management |
| `performance.py` | 669 | Performance auto-tuning |
| `cli.py` | 620 | Command-line interface |

### Specialized Modules

| Module | Purpose |
|--------|---------|
| `src/perspective/` | Multi-perspective extraction |
| `src/retriever/` | Hierarchical retrieval system |
| `src/ingestion/` | Document processing pipeline |
| `src/core/` | Core utilities, secure config |
| `src/utils/` | Helper functions |

## Data Flow

### Chat Request Flow

```
User Query
    │
    ▼
┌─────────────┐
│ API Layer   │ Validate API key
│ /chat       │ Parse request
└─────────────┘
    │
    ▼
┌─────────────┐
│ Chat Engine │ retrieve_context()
│             │ Format context
└─────────────┘
    │
    ▼
┌─────────────┐
│ Retriever   │ Vector search
│             │ Rank results
└─────────────┘
    │
    ▼
┌─────────────┐
│ LLM         │ Generate answer
│             │ Add citations
└─────────────┘
    │
    ▼
Response to User
```

### Document Ingestion Flow

```
PDF Document
    │
    ▼
┌─────────────┐
│ Ingestion   │ Extract text
│ Pipeline    │ Detect format
└─────────────┘
    │
    ▼
┌─────────────┐
│ Chunker     │ Split into chunks
│             │ Add metadata
└─────────────┘
    │
    ▼
┌─────────────┐
│ Embedder    │ Generate vectors
│             │ Using MiniLM
└─────────────┘
    │
    ▼
┌─────────────┐
│ ChromaDB    │ Store vectors
│             │ Index for search
└─────────────┘
```

## Security Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Security Layers                             │
├─────────────────────────────────────────────────────────────────┤
│  Layer 1: API Key Authentication                                │
│  - X-API-Key header required                                    │
│  - Constant-time comparison (secrets.compare_digest)           │
│  - Environment variable storage (ALP_API_KEY)                   │
├─────────────────────────────────────────────────────────────────┤
│  Layer 2: Rate Limiting                                         │
│  - Per-endpoint limits                                          │
│  - IP-based tracking                                            │
│  - Lockout after failed attempts                                │
├─────────────────────────────────────────────────────────────────┤
│  Layer 3: Input Validation                                      │
│  - File type checking                                           │
│  - Size limits                                                   │
│  - Path traversal prevention                                    │
├─────────────────────────────────────────────────────────────────┤
│  Layer 4: Audit Logging                                         │
│  - All auth events logged                                       │
│  - Failed attempts tracked                                      │
│  - Security events recorded                                     │
└─────────────────────────────────────────────────────────────────┘
```

## Configuration

| File | Purpose |
|------|---------|
| `config.yaml` | Main configuration (model, paths, features) |
| `.env` | Secrets (API keys, passwords) - **NEVER COMMIT** |
| `.env.example` | Template for environment variables |

## Refactoring Plan (Week 4)

### api/app.py Split

```
api/
├── app.py              (~100 lines) - App factory
├── routers/
│   ├── chat.py         (~200 lines) - /chat endpoints
│   ├── documents.py    (~150 lines) - /documents endpoints
│   ├── ingest.py       (~150 lines) - /ingest endpoints
│   ├── perspectives.py (~200 lines) - Multi-perspective endpoints
│   ├── backup.py       (~100 lines) - /backup endpoints
│   └── metrics.py      (~100 lines) - /metrics endpoints
├── middleware/
│   ├── auth.py         (~100 lines) - Authentication
│   └── rate_limit.py   (~80 lines)  - Rate limiting
├── core/
│   ├── config.py       (~50 lines)  - Config loading
│   └── dependencies.py (~50 lines)  - FastAPI deps
└── services/
    ├── chat_service.py (~200 lines) - Chat logic
    └── ingest_service.py (~150 lines) - Ingestion logic
```

### src/chat.py Split

```
src/
├── chat/
│   ├── __init__.py
│   ├── engine.py       (~150 lines) - ChatEngine class
│   ├── retriever.py    (~150 lines) - Context retrieval
│   ├── prompts.py      (~100 lines) - Prompt templates
│   └── citations.py    (~100 lines) - Source formatting
```

## Dependencies

### Backend (Python)

```
FastAPI      - Web framework
ChromaDB     - Vector database
LangChain    - RAG framework
Transformers - LLM models
PyMuPDF      - PDF processing
bcrypt       - Password hashing
cryptography - Encryption
```

### Frontend (TypeScript)

```
Lit          - Web components
Vite         - Build tool
TypeScript   - Type safety
```

## Performance Targets

| Metric | Target |
|--------|--------|
| Simple query response | < 2 seconds |
| Complex query response | < 10 seconds |
| First-time setup | < 5 minutes |
| Document ingestion | < 30 seconds per page |
| Memory usage (CPU) | < 4 GB |

## Monitoring

- Health endpoint: `/health`
- Status endpoint: `/status`
- Metrics endpoint: `/metrics`
- Audit logs: `logs/security_audit.log`
