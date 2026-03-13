# ALP Architecture Guide

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ALP - Autonomous Learning Partner                │
└─────────────────────────────────────────────────────────────────────────────┘

                              USER INTERFACE LAYER
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────────┐
│   CLI (main.py)  │  │  FastAPI (api/) │  │   Frontend (frontend-v2/)   │
│   - Menu-driven  │  │  - REST API      │  │   - React/Lit Web Components│
│   - Rich UI      │  │  - WebSocket     │  │   - TypeScript             │
└────────┬─────────┘  └────────┬─────────┘  └──────────────┬───────────────┘
         │                     │                            │
         └─────────────────────┼────────────────────────────┘
                               │
         ┌─────────────────────▼────────────────────────────┐
         │            BUSINESS LOGIC LAYER (src/)             │
         │  ┌─────────────────────────────────────────────┐   │
         │  │           ALPBusinessLogic                  │   │
         │  │  - ingest_documents()                      │   │
         │  │  - chat_with_knowledge_base()              │   │
         │  │  - run_audit()                             │   │
         │  │  - create_backup()                         │   │
         │  │  - show_dashboard()                        │   │
         │  │  - perspective_chat()                      │   │
         │  │  - manage_domains()                        │   │
         │  └─────────────────────────────────────────────┘   │
         └─────────────────────┬────────────────────────────┘
                               │
         ┌─────────────────────┼─────────────────────────────┐
         │                     │                             │
         ▼                     ▼                             ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐
│   CHAT ENGINE   │  │   INGESTION     │  │   LEARNING MODULE      │
│   (RAG Pipeline)│  │   (Pipeline)    │  │   (Autonomous)         │
├─────────────────┤  ├─────────────────┤  ├─────────────────────────┤
│ - Retriever     │  │ - PDF Processor │  │ - Goal Engine          │
│ - Generator     │  │ - Vision Loader │  │ - Goal Decomposer      │
│ - ChromaDB      │  │ - Audio Loader  │  │ - Resource Discovery  │
│ - CLARA         │  │ - Text Chunker  │  │ - Learning Processor  │
│ - Perspectives  │  │ - Embeddings    │  │ - Evaluator           │
└────────┬────────┘  └────────┬────────┘  └────────────┬────────────┘
         │                   │                        │
         └───────────────────┼────────────────────────┘
                             │
         ┌───────────────────▼───────────────────────┐
         │            DATA LAYER                     │
         │  ┌─────────────┐  ┌──────────────────┐   │
         │  │  ChromaDB   │  │  SQLite (learning)│   │
         │  │  (Vectors)  │  │  - Goals          │   │
         │  │             │  │  - Resources      │   │
         │  │             │  │  - Insights       │   │
         │  └─────────────┘  └──────────────────┘   │
         │  ┌─────────────┐  ┌──────────────────┐   │
         │  │  PDF Files  │  │  Encrypted       │   │
         │  │  (storage)  │  │  Backups         │   │
         │  └─────────────┘  └──────────────────┘   │
         └────────────────────────────────────────────┘
```

---

## Core Modules

### 1. Main Application Layer (`main.py`)

**Entry Point**: `main.py`
- Initializes all modules
- Handles authentication flow
- Runs main menu loop (11 options)

**Menu Options**:
```
0. Exit
1. Ingest New Books         - Process PDFs from data/new_books/
2. Chat with Knowledge Base - Ask questions
3. Run Audit               - Consistency checking
4. Create Backup          - Encrypted backup
5. Show Dashboard         - System health/metrics
6. Settings               - Configuration
7. Manual Auto-Pilot Test - Test automation
8. Performance Tuning     - Optimize settings
9. Multi-Perspective Chat - Balanced analysis
10. Manage Domains        - Knowledge domains
11. View Conflicts        - Conflict detection
```

---

### 2. Chat Engine (RAG Pipeline) - "The Thinker"

**Location**: `src/chat_engine.py`

```
User Query
    │
    ▼
┌─────────────────┐
│  Retriever      │◄──── ChromaDB (Vector Store)
│ (src/chat/)     │
└────────┬────────┘
         │ Retrieved chunks
         ▼
┌─────────────────┐
│ Context Builder │──── Prompt Template
│ (src/chat/)    │
└────────┬────────┘
         │ Formatted prompt
         ▼
┌─────────────────┐
│ Generator       │──── LLM (Ollama/Llama3)
│ (src/chat/)    │
└────────┬────────┘
         │ Answer + Citations
         ▼
    User Response
```

**Key Components**:

| Component | File | Purpose |
|-----------|------|---------|
| ChatEngine | `chat_engine.py` | Main orchestrator |
| Retriever | `chat/retriever.py` | ChromaDB retrieval |
| Generator | `chat/generator.py` | LLM answer generation |
| Prompts | `chat/prompts.py` | Prompt templates |
| Context | `chat/context.py` | Context formatting |

**Retrieval Strategies**:
- **Standard**: Direct ChromaDB query
- **Hierarchical**: PageIndex for large documents
- **Deep**: CLARA for 50+ page documents

---

### 3. Ingestion Pipeline - "The Processor"

**Location**: `src/ingestion/`

```
Source File/URL
    │
    ▼
┌─────────────────┐
│ UniversalLoader │──── Auto-detect type
│ (pipeline.py)   │
└────────┬────────┘
         │
    ┌────┴────┬────────────┐
    ▼         ▼            ▼
┌───────┐ ┌──────┐   ┌────────┐
│  PDF  │ │Audio │   │ Video  │
│Loader │ │Loader│   │ Loader │
└───┬───┘ └──┬───┘   └───┬────┘
    │        │            │
    ▼        ▼            ▼
┌─────────────────┐
│  Text Chunker   │──── Split into chunks
│ (text_chunker) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Embedding Gen   │──── Vector embeddings
│ (embedding_gen) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  ChromaDB       │──── Vector storage
│  Manager        │
└─────────────────┘
```

**Supported Sources**:

| Source Type | Loader | Processing |
|-------------|--------|------------|
| PDF (standard) | PyMuPDF | Text extraction |
| PDF (vision) | DeepSeek/MinerU/Marker | Layout-preserving |
| YouTube | yt-dlp + Whisper | Audio + transcription |
| Audio files | Whisper | Transcription |
| Video files | yt-dlp + Whisper | Audio + transcription |
| Code repos | Code loader | AST parsing |

---

### 4. Autonomous Learning Module - "The Learner"

**Location**: `src/learning/`

This is ALP's key differentiator - a complete self-directed learning system.

```
User: "Master DeFi yield strategies in 30 days"
    │
    ▼
┌──────────────────────────────────────────────┐
│              Goal Engine                     │
│  - Create goal (ACTIVE state)                │
│  - Track progress                            │
│  - Manage state transitions                  │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│           Goal Decomposer                    │
│  LLM generates:                              │
│  - 5-8 sub-topics                           │
│  - 10-15 search queries                     │
│  - Priority order                           │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│          Resource Finder                     │
│  Parallel search:                           │
│  - arXiv (academic papers)                  │
│  - YouTube (videos)                        │
│  - Podcasts (episodes)                     │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│           Approval Queue                     │
│  - Auto-approve from trusted sources        │
│  - Manual approval for new sources          │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│         Learning Processor                   │
│  1. Extract content                         │
│  2. Chunk + embed                          │
│  3. Extract insights (LLM)                 │
│  4. DELETE raw (zero-retention)            │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│         Goal Completion                      │
│  - Progress: resources_consumed/total       │
│  - Status: COMPLETED or FAILED             │
└──────────────────────────────────────────────┘
```

**Key Classes**:

| Class | File | Purpose |
|-------|------|---------|
| GoalEngine | `goal_engine.py` | State machine for goals |
| GoalDecomposer | `goal_decomposer.py` | LLM-based planning |
| ResourceFinder | `discovery/resource_finder.py` | Multi-source discovery |
| LearningProcessor | `learning_processor.py` | Content to insights |
| DatabaseManager | `database.py` | SQLite storage |

---

### 5. Multi-Perspective System

**Location**: `src/perspective/`

```
User: "What are viewpoints on AI regulation?"
    │
    ▼
┌──────────────────────────────────────────────┐
│        Perspective Extractor                  │
│  Analyzes documents for:                     │
│  - PRO viewpoints                           │
│  - CON viewpoints                           │
│  - NEUTRAL viewpoints                       │
└────────────────────┬─────────────────────────┘
                     │
         ┌───────────┴───────────┐
         ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│Conflict Detector│    │Confidence Calc │
│ Finds opposing  │    │ Statistical    │
│ perspectives    │    │ scoring        │
└────────┬────────┘    └─────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│           Response Synthesis                │
│  - Grouped perspectives                     │
│  - Detected conflicts                        │
│  - Confidence scores                        │
└──────────────────────────────────────────────┘
```

---

### 6. Security Module

**Location**: `src/security.py`

| Feature | Implementation |
|---------|----------------|
| Password Hashing | bcrypt (12 rounds) |
| Key Derivation | PBKDF2HMAC (600k iterations) |
| Backup Encryption | Fernet (AES-128) |
| Rate Limiting | 3 attempts, 5-min lockout |
| Audit Logging | Security events to log file |

---

### 7. API Layer

**Location**: `api/`

```
Client Request
    │
    ▼
┌─────────────────┐
│ FastAPI App    │
│ (app.py)       │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼         ▼         ▼
┌───────┐ ┌──────┐ ┌────────┐ ┌───────┐
│ Chat  │ │Ingest│ │Perspect│ │Backup │
│Router │ │Router│ │ Router │ │Router │
└───┬───┘ └──┬───┘ └───┬────┘ └───┬───┘
    │        │        │          │
    └────────┴────────┴──────────┘
             │
             ▼
      Backend Services
```

**API Routers**:

| Router | File | Endpoints |
|--------|------|-----------|
| Chat | `routers/chat.py` | /chat, /chat/batch |
| Ingest | `routers/ingest.py` | /ingest, /ingest_media |
| Documents | `routers/documents.py` | /documents, /upload |
| Perspectives | `routers/perspectives.py` | /chat/perspectives, /domains, /conflicts |
| Backup | `routers/backup.py` | /backup |
| Metrics | `routers/metrics.py` | /status, /config |
| Settings | `routers/settings.py` | /settings |

---

## Data Flow Examples

### Example 1: Document Q&A

```
1. User adds PDF to data/new_books/
2. Runs "Ingest" from menu
3. Pipeline: PDF → Text → Chunks → Embeddings → ChromaDB
4. User asks question
5. Retriever finds relevant chunks
6. Generator creates answer with citations
7. User receives answer + sources
```

### Example 2: Autonomous Learning

```
1. User sets goal: "Learn Python in 30 days"
2. GoalEngine creates ACTIVE goal
3. GoalDecomposer generates sub-topics + queries
4. ResourceFinder discovers YouTube, arXiv, podcasts
5. Approval queue - auto-approve trusted sources
6. LearningProcessor extracts insights + deletes raw
7. Progress tracked until goal COMPLETED
```

---

## Configuration

**Main Config**: `config.yaml` (318 lines)

Key Sections:
- `model` - LLM and embedding settings
- `chromadb` - Vector database
- `text_processing` - Chunking parameters
- `rag` - Retrieval settings
- `universal_ingestion` - PDF/Audio loaders
- `clara` - Deep context
- `perspectives` - Multi-perspective settings
- `security` - Authentication
- `backup` - Backup settings

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.8+ |
| API | FastAPI |
| Frontend | React/Lit, TypeScript |
| Vector DB | ChromaDB |
| Relational DB | SQLite (learning module) |
| Embeddings | sentence-transformers |
| LLM | Ollama (Llama3, etc.) |
| Audio | Whisper |
| Security | bcrypt, cryptography |
| UI | Rich (CLI) |

---

## Testing

**Test Structure**:
```
tests/
├── unit/              # Unit tests
│   ├── test_chat_*.py
│   ├── test_ingest_*.py
│   ├── test_perspective_*.py
│   └── ...
├── integration/       # Integration tests
├── e2e/             # End-to-end tests
└── learning/        # Learning module tests
```

**Test Commands**:
```bash
pytest              # Run all tests
pytest --cov=src    # With coverage
pytest tests/unit/  # Unit only
```
