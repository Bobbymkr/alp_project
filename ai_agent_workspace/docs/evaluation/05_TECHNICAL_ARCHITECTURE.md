# ALP Project - Technical Architecture

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Technical Leadership  
**Project Version:** 4.0.0

---

## Executive Summary

This document provides a comprehensive technical architecture review of ALP, designed for CTOs, VPs of Engineering, and Solution Architects. It covers system design, component analysis, data flow, integration patterns, and technical recommendations.

---

## Architecture Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           PRESENTATION LAYER                             │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │  CLI Interface  │  │  Web Frontend   │  │   REST API      │          │
│  │   (Rich/TUI)    │  │ (TypeScript)    │  │   (FastAPI)     │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          APPLICATION LAYER                               │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │ Business Logic  │  │  Chat Engine    │  │ Ingestion Pipeline│        │
│  │   (ALP Core)    │  │   (RAG System)  │  │   (Documents)    │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
│                                                                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │ Security Layer  │  │ Analytics Engine│  │ Perspective Engine│        │
│  │  (Auth/Encrypt) │  │   (Monitoring)  │  │  (Multi-View)    │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                             DATA LAYER                                   │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │   ChromaDB      │  │   File System   │  │   SQLite        │          │
│  │ (Vector Store)  │  │   (Documents)   │  │  (Learning DB)  │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          INFRASTRUCTURE LAYER                            │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │  Model Runtime  │  │  GPU/CPU Host   │  │  Backup System  │          │
│  │ (Transformers)  │  │  (Hardware)     │  │  (Encryption)   │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘
```

### Architecture Principles

| Principle | Implementation |
|-----------|----------------|
| Privacy by Design | All processing local, no external calls |
| Offline First | Zero internet dependency for core features |
| Modularity | Clean separation of concerns |
| Graceful Degradation | CPU fallback when GPU unavailable |
| Security First | Encryption, auth, audit logging |

---

## Core Components

### 1. Ingestion Pipeline

**Purpose:** Process and index documents into the vector store.

**Location:** `src/ingest.py`, `src/ingestion/`

**Architecture:**

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Input     │───▶│   Process   │───▶│   Chunk     │───▶│   Embed     │
│  Detection  │    │   Extract   │    │   Split     │    │   Store     │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
      │                  │                  │                  │
      ▼                  ▼                  ▼                  ▼
 ┌─────────┐       ┌─────────┐       ┌─────────┐       ┌─────────┐
 │ PDF     │       │ PyMuPDF │       │ 500 char│       │ MiniLM  │
 │ Audio   │       │ Vision  │       │ 50 overlap│     │ ChromaDB│
 │ Video   │       │ Whisper │       │ Smart sep│      │ Metadata│
 │ Code    │       │ Loader  │       │          │      │         │
 └─────────┘       └─────────┘       └─────────┘       └─────────┘
```

**Supported Formats:**
- PDF (standard and vision-based)
- Audio (MP3, WAV, M4A, FLAC, AAC, OGG)
- Video (MP4, AVI, MKV, MOV, WEBM)
- Code (Python, JavaScript, TypeScript, Java, Markdown)

**Key Classes:**
| Class | File | Responsibility |
|-------|------|----------------|
| `IngestionOrchestrator` | `src/ingest.py` | Pipeline coordination |
| `VisionPDFLoader` | `src/ingestion/vision_loader.py` | Complex PDF layouts |
| `AudioLoader` | `src/ingestion/audio_loader.py` | Audio transcription |
| `TextChunker` | `src/ingestion/text_chunker.py` | Text segmentation |
| `EmbeddingGenerator` | `src/ingestion/embedding_generator.py` | Vector creation |

---

### 2. Chat Engine (RAG System)

**Purpose:** Answer questions using retrieval-augmented generation.

**Location:** `src/chat.py`, `src/chat/`, `src/retriever/`

**Architecture:**

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CHAT ENGINE FLOW                             │
└─────────────────────────────────────────────────────────────────────┘

User Question
      │
      ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Query     │────▶│   Retrieve  │────▶│   Context   │
│  Embedding  │     │   Chunks    │     │   Builder   │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
      ┌────────────────────┼────────────────────┐
      │                    │                    │
      ▼                    ▼                    ▼
┌───────────┐       ┌───────────┐       ┌───────────┐
│  Standard │       │   CLARA   │       │ Hierarch. │
│  Retrieval│       │ Deep Ctx  │       │  PageIdx  │
└───────────┘       └───────────┘       └───────────┘
      │                    │                    │
      └────────────────────┼────────────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │    Prompt   │
                    │   Building  │
                    └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │    LLM      │
                    │ Generation  │
                    └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   Response  │
                    │ + Citations │
                    └─────────────┘
```

**Key Features:**
- Semantic similarity search (cosine distance)
- Anti-hallucination prompts
- Source citation extraction
- Multi-perspective analysis
- Confidence scoring

**Configuration:**
```yaml
rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
  strict_mode: true
  include_citations: true
```

---

### 3. CLARA Deep Context System

**Purpose:** Handle complex queries requiring deep context across multiple documents.

**Location:** `src/clara_fallback.py`, integrated in `src/chat.py`

**Architecture:**

```
┌─────────────────────────────────────────────────────────────────────┐
│                      CLARA DEEP CONTEXT SYSTEM                       │
└─────────────────────────────────────────────────────────────────────┘

Standard Retrieval Failed?
           │
           ▼
    ┌─────────────┐
    │   Context   │
    │   Length    │
    │   Check     │
    └─────────────┘
           │
           │ > threshold
           ▼
    ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
    │   Retrieve  │────▶│   Compress  │────▶│   Store in  │
    │   All Chunks│     │   Context   │     │ Deep Coll.  │
    └─────────────┘     └─────────────┘     └─────────────┘
           │                   │                   │
           │                   │                   │
           ▼                   ▼                   ▼
    ┌─────────────────────────────────────────────────────┐
    │              Dual Collection Architecture           │
    │  ┌─────────────────┐  ┌─────────────────┐           │
    │  │ Standard Coll.  │  │   Deep Coll.    │           │
    │  │ (alp_knowledge) │  │(alp_deep_know)  │           │
    │  └─────────────────┘  └─────────────────┘           │
    └─────────────────────────────────────────────────────┘
```

**Configuration:**
```yaml
clara:
  enabled: true
  compression_model: microsoft/DialoGPT-medium
  deep_collection_name: alp_deep_knowledge_base
  compression_threshold: 4096
  max_context_length: 10000
  cpu_fallback_enabled: true
```

---

### 4. Multi-Perspective Engine

**Purpose:** Extract and analyze multiple viewpoints from documents.

**Location:** `src/perspective/`

**Architecture:**

```
┌─────────────────────────────────────────────────────────────────────┐
│                   MULTI-PERSPECTIVE ENGINE                           │
└─────────────────────────────────────────────────────────────────────┘

User Query
      │
      ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Perspective│────▶│  Confidence │────▶│   Conflict  │
│  Extractor  │     │   Scoring   │     │  Detection  │
└─────────────┘     └─────────────┘     └─────────────┘
      │                   │                   │
      ▼                   ▼                   ▼
┌───────────┐       ┌───────────┐       ┌───────────┐
│   Pro     │       │  Vector   │       │  Similar  │
│   Con     │       │  Similar. │       │  Clusters │
│  Neutral  │       │  Source   │       │  Detected │
│  Viewpoints│      │  Auth.    │       │  Conflicts│
└───────────┘       └───────────┘       └───────────┘
```

**API Endpoints:**
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/chat/perspectives` | POST | Get multi-perspective analysis |
| `/domains` | GET | List all domains |
| `/domains/request` | POST | Request new domain |
| `/conflicts` | GET | List detected conflicts |
| `/conflicts/{id}` | GET | Get conflict details |

---

### 5. Security Layer

**Purpose:** Authentication, authorization, encryption, and audit logging.

**Location:** `src/security.py`, `api/security.py`

**Architecture:**

```
┌─────────────────────────────────────────────────────────────────────┐
│                       SECURITY ARCHITECTURE                          │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│    Auth     │────▶│   Session   │────▶│   Access    │
│  (bcrypt)   │     │  Management │     │   Control   │
└─────────────┘     └─────────────┘     └─────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────┐
│                      Authentication Flow                     │
│                                                             │
│  1. Password Hash (bcrypt, 12 rounds)                      │
│  2. Rate Limiting (3 attempts, 5 min lockout)              │
│  3. API Key Validation (environment variable)              │
│  4. Audit Logging (security_audit.log)                     │
└─────────────────────────────────────────────────────────────┘
```

**Features:**
- bcrypt password hashing (12 rounds)
- API key authentication via environment variable
- Account lockout after failed attempts
- Encrypted backups (AES-256)
- Audit logging

---

### 6. Analytics Engine

**Purpose:** System monitoring and performance metrics.

**Location:** `src/analytics.py`

**Metrics Provided:**
| Metric | Description |
|--------|-------------|
| System Memory | RAM usage percentage |
| CPU Usage | Processor utilization |
| Database Size | ChromaDB disk usage |
| Document Count | Number of indexed documents |
| Response Times | Query latency tracking |
| Model Status | LLM/embedding model health |

---

## Data Architecture

### Vector Store (ChromaDB)

**Collections:**

| Collection | Purpose | Distance Metric |
|------------|---------|-----------------|
| `alp_knowledge_base` | Standard retrieval | Cosine |
| `alp_deep_knowledge_base` | CLARA deep context | Cosine |

**Document Schema:**
```python
{
    "id": "chunk_uuid",
    "embedding": [float, ...],  # 384 dimensions
    "metadata": {
        "source": "document.pdf",
        "page": 42,
        "chunk_index": 5,
        "file_hash": "sha256...",
        "timestamp": "2026-02-23T10:00:00Z"
    },
    "document": "chunk text content..."
}
```

### Learning Database (SQLite)

**Location:** `data/domains/learning.db`

**Tables:**
| Table | Purpose |
|-------|---------|
| `learning_goals` | User-defined learning objectives |
| `sources` | Discovered learning resources |
| `evaluations` | Content quality assessments |
| `domains` | Subject area definitions |

---

## Integration Architecture

### API Design

**Framework:** FastAPI

**Structure:**
```
api/
├── app.py              # Main application
├── security.py         # Auth middleware
├── routers/
│   ├── chat.py         # Chat endpoints
│   ├── ingest.py       # Document ingestion
│   ├── perspectives.py # Multi-perspective
│   ├── documents.py    # Document management
│   ├── backup.py       # Backup operations
│   ├── metrics.py      # Performance metrics
│   └── general.py      # System status
├── validators/
│   ├── chat.py         # Request validation
│   ├── upload.py       # File upload validation
│   └── source.py       # Source validation
└── middleware/
    └── rate_limit.py   # Rate limiting
```

**Key Endpoints:**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/chat` | POST | Single query |
| `/chat/batch` | POST | Multiple queries |
| `/chat/perspectives` | POST | Multi-perspective analysis |
| `/ingest` | POST | Process documents |
| `/status` | GET | System health |
| `/domains` | GET | List domains |
| `/conflicts` | GET | List conflicts |

---

## Deployment Architecture

### Single Server Deployment

```
┌─────────────────────────────────────────────────────────────────────┐
│                        SINGLE SERVER                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    Docker Container                          │    │
│  │  ┌───────────┐  ┌───────────┐  ┌───────────┐                │    │
│  │  │ Frontend  │  │  FastAPI  │  │ ChromaDB  │                │    │
│  │  │  (Nginx)  │  │  Backend  │  │  Storage  │                │    │
│  │  └───────────┘  └───────────┘  └───────────┘                │    │
│  │                       │                                      │    │
│  │  ┌───────────────────────────────────────────────────────┐  │    │
│  │  │              Model Runtime (GPU/CPU)                   │  │    │
│  │  │  • Sentence Transformers                              │  │    │
│  │  │  • LLM (Llama3 / TinyLlama)                          │  │    │
│  │  └───────────────────────────────────────────────────────┘  │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  Volumes:                                                           │
│  • ./data → Document storage                                        │
│  • ./logs → Application logs                                        │
│  • ./backups → Encrypted backups                                    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Hardware Requirements

| Component | Minimum | Recommended | Production |
|-----------|---------|-------------|------------|
| CPU | 4 cores | 8 cores | 16+ cores |
| RAM | 8 GB | 16 GB | 32+ GB |
| GPU | None | RTX 3060 | RTX 4070+ |
| Storage | 50 GB | 100 GB | 500+ GB SSD |
| Network | Any | Gigabit | 10 Gbps |

---

## Performance Characteristics

### Query Performance

| Operation | GPU | CPU |
|-----------|-----|-----|
| Query embedding | <50ms | 100-200ms |
| Vector search | <100ms | 200-500ms |
| LLM generation | 5-10s | 30-60s |
| Total latency | 5-10s | 30-60s |

### Ingestion Performance

| Document Type | GPU | CPU |
|---------------|-----|-----|
| PDF (per page) | 0.3s | 1.5s |
| Audio (per min) | 2s | 10s |
| Video (per min) | 3s | 15s |

---

## Technical Debt

### Current Issues

| Issue | Severity | Effort | Priority |
|-------|----------|--------|----------|
| No async in core modules | Medium | 2 weeks | High |
| HTTPS not enforced | High | 1 week | Critical |
| No CI/CD pipeline | High | 1 week | High |
| Missing type hints (partial) | Low | Ongoing | Medium |

### Recommended Improvements

1. **Implement Async Patterns**
   - Convert core modules to async
   - Improve concurrent request handling
   - Reduce latency under load

2. **Add HTTPS Support**
   - SSL/TLS termination
   - Secure cookie handling
   - HSTS headers

3. **Establish CI/CD**
   - GitHub Actions workflow
   - Automated testing
   - Deployment automation

---

## Conclusion

ALP demonstrates a well-architected system with clear separation of concerns and modern design patterns. The RAG implementation is production-ready, with advanced features like CLARA and multi-perspective analysis. Key areas for improvement are infrastructure maturity (CI/CD, HTTPS) rather than core architecture.

---

**Prepared by:** ALP Evaluation Team  
**Review Date:** February 2026

---

*Related Documents:*
- [Technology Stack](06_TECHNOLOGY_STACK.md)
- [Scalability Assessment](07_SCALABILITY_ASSESSMENT.md)
- [Technical Debt](08_TECHNICAL_DEBT.md)
- [API Reference](10_API_REFERENCE.md)
