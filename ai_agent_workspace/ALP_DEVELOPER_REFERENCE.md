# ALP Developer Reference -- From Zero to Full Understanding

**ALP = Autonomous Learning Partner**
**Version: 4.0.0 | License: MIT | Author: Bobby Kumar**

This document tells you everything about this project. It is for a developer who wants to take this project and make it better. Read it from top to bottom to go from 0% to 100% understanding.

---

## Table of Contents

1. [What Is This Project](#1-what-is-this-project)
2. [The Big Picture](#2-the-big-picture)
3. [How To Set It Up](#3-how-to-set-it-up)
4. [Folder Map](#4-folder-map)
5. [Backend -- Python Side](#5-backend----python-side)
6. [API Layer -- FastAPI](#6-api-layer----fastapi)
7. [Frontend -- TypeScript Side](#7-frontend----typescript-side)
8. [Configuration](#8-configuration)
9. [Data Flow -- How a Question Gets Answered](#9-data-flow----how-a-question-gets-answered)
10. [Data Flow -- How a Document Gets Eaten](#10-data-flow----how-a-document-gets-eaten)
11. [Security System](#11-security-system)
12. [Learning System](#12-learning-system)
13. [Perspective System](#13-perspective-system)
14. [Analytics and Performance](#14-analytics-and-performance)
15. [Testing](#15-testing)
16. [Docker and Deployment](#16-docker-and-deployment)
17. [Known Problems and Debt](#17-known-problems-and-debt)
18. [Where To Push Next](#18-where-to-push-next)

---

## 1. What Is This Project

ALP is a **private, offline AI system** that reads your documents (PDFs, audio, video, code) and answers questions about them. It uses a method called **RAG** (Retrieval-Augmented Generation).

In simple words:

- You give it your files.
- It breaks files into small pieces and stores them as math vectors.
- When you ask a question, it finds the best pieces and gives them to an AI model.
- The AI model writes an answer using only those pieces. It does not make things up.

**Why does it exist?** Privacy. Nothing leaves your machine. No cloud. No outside calls. Everything runs on your own hardware.

**Who is the user?** Someone who wants to learn from a large set of documents. A student, a researcher, or someone who just has many PDFs and wants answers fast.

---

## 2. The Big Picture

The project has three main parts:

```
+------------------+       +------------------+       +------------------+
|                  |       |                  |       |                  |
|   Frontend       | ----> |   API Server     | ----> |   Backend Core   |
|   (TypeScript)   |       |   (FastAPI)      |       |   (Python)       |
|                  |       |                  |       |                  |
+------------------+       +------------------+       +------------------+
                                                             |
                                                             v
                                                      +------------------+
                                                      |                  |
                                                      |   ChromaDB       |
                                                      |   (Vector DB)    |
                                                      |                  |
                                                      +------------------+
```

- **Frontend**: A browser app built with TypeScript and Vite. It talks to the API.
- **API Server**: A FastAPI Python server. It takes HTTP requests and calls the backend.
- **Backend Core**: The Python code that does the real work. It reads PDFs, makes vectors, runs the AI model, and answers questions.
- **ChromaDB**: The database. It stores document pieces as vectors so we can search by meaning.

There is also a **CLI** (command-line interface). You can use ALP without the browser by running `alp` in the terminal.

---

## 3. How To Set It Up

### What You Need

| Thing | Minimum | Best |
|-------|---------|------|
| Python | 3.8+ | 3.10+ |
| RAM | 8 GB | 16 GB+ |
| GPU | Not needed | NVIDIA with CUDA |
| Node.js | 18+ | Latest LTS |
| OS | Windows, Linux, macOS | Any |

### Steps

**Backend:**

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
pip install -e ".[dev]"
```

This installs the package in "editable" mode. Any code change takes effect right away.

**Frontend (v2):**

```bash
cd frontend-v2
npm install
npm run dev
```

The frontend runs on `http://localhost:5173` by default.

**API server:**

```bash
# Option 1: Using the CLI
alp --api

# Option 2: Using uvicorn directly
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

The API runs on `http://localhost:8000`. API docs are at `http://localhost:8000/docs`.

**Environment file:**

```bash
cp .env.example .env
```

Open `.env` and set `ALP_API_KEY` to a real key. Generate one with:

```bash
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
```

---

## 4. Folder Map

Here is what each folder does. Read this carefully.

```
alp_project/
|
|-- main.py                    # Entry point for CLI. The "door" of the app.
|-- start_api.py               # Entry point to start the API server.
|-- config.yaml                # All settings for the system.
|-- pyproject.toml             # Python package definition and tool settings.
|-- requirements.txt           # Python dependencies list.
|-- .env.example               # Template for secrets (API keys).
|-- Dockerfile                 # Docker image for the backend.
|-- Dockerfile.frontend        # Docker image for the frontend.
|-- docker-compose.yml         # Runs both backend and frontend together.
|
|-- src/                       # ALL backend logic lives here.
|   |-- __init__.py
|   |-- chat.py                # The RAG chat engine (original, 1114 lines).
|   |-- chat_engine.py         # Refactored chat engine (705 lines). Uses composable parts.
|   |-- ingest.py              # Wrapper that re-exports ingestion modules.
|   |-- security.py            # Password hashing, encryption, auth, rate limiting.
|   |-- analytics.py           # System health, latency tests, performance tuning.
|   |-- business_logic.py      # Orchestrates ingestion, chat, audit, backup, dashboard.
|   |-- cli.py                 # The Rich terminal interface (menus, prompts, display).
|   |-- audit.py               # Document consistency checking.
|   |-- performance.py         # Performance monitoring.
|   |-- performance_tuner.py   # Auto-tuning of chunk sizes and tokens.
|   |-- focus_roles.py         # Role definitions (not heavily used).
|   |-- clara_fallback.py      # Fallback manager for CLARA deep context.
|   |-- secure_keys.py         # Secure key management.
|   |
|   |-- ingestion/             # The document processing pipeline (refactored).
|   |   |-- pdf_processor.py       # Reads PDFs using PyMuPDF.
|   |   |-- text_chunker.py        # Splits text into small pieces.
|   |   |-- embedding_generator.py # Turns text into math vectors.
|   |   |-- chromadb_manager.py    # Stores vectors in ChromaDB.
|   |   |-- pipeline.py           # Orchestrates the full ingest flow.
|   |   |-- async_pipeline.py     # Async version for parallel processing.
|   |   |-- vision_loader.py      # Basic vision/OCR loading.
|   |   |-- enhanced_vision_loader.py  # Advanced vision with MinerU/DeepSeek.
|   |   |-- audio_loader.py       # Audio/video transcription using Whisper.
|   |   |-- code_loader.py        # Ingests source code files.
|   |   |-- vision/               # Vision sub-modules.
|   |
|   |-- learning/              # Autonomous learning system.
|   |   |-- models.py             # Data models (Goal, Source, Job, etc.).
|   |   |-- goal_engine.py        # State machine for learning goals.
|   |   |-- goal_decomposer.py    # Breaks a big goal into small steps.
|   |   |-- source_manager.py     # Tracks approved content sources.
|   |   |-- queue_manager.py      # Resource approval workflow.
|   |   |-- learning_processor.py # Processes discovered content.
|   |   |-- evaluator.py          # Tests if the system learned well.
|   |   |-- cli.py                # CLI for the learning module.
|   |   |-- database.py           # Database for learning state.
|   |   |-- discovery/            # Content discovery.
|   |   |-- extraction/           # Insight extraction from content.
|   |   |-- scraping/             # Web scraping with rate limits.
|   |   |-- transcription/        # Audio transcription services.
|   |
|   |-- perspective/           # Multi-perspective analysis.
|   |   |-- models.py             # PerspectiveMetadata, ConflictCluster, etc.
|   |   |-- extractor.py          # Classifies chunks as pro/con/neutral.
|   |   |-- confidence.py         # Statistical confidence scoring.
|   |   |-- conflict.py           # Finds contradictions between sources.
|   |   |-- domain.py             # Domain-specific configuration.
|   |   |-- prompts.py            # LLM prompts for perspective analysis.
|   |   |-- integration.py        # Plugs into the ingestion pipeline.
|   |
|   |-- core/                  # Shared utilities.
|   |   |-- config_handler.py     # YAML config loading.
|   |   |-- history.py            # Chat history tracking.
|   |   |-- secure_config.py      # Secure configuration management.
|   |   |-- retriever.py          # Base retriever logic.
|   |   |-- logging_utils.py      # Logging setup.
|   |   |-- file_utils.py         # File operations.
|   |   |-- time_utils.py         # Time helpers.
|   |   |-- display.py            # Display helpers.
|   |
|   |-- retriever/             # Advanced retrieval.
|   |   |-- hierarchical_retriever.py  # Two-step retrieval (PageIndex).
|   |
|   |-- components/            # Reusable components.
|   |-- migration/             # Data migration scripts.
|   |-- personas/              # Persona configurations.
|   |-- utils/                 # Extra utilities.
|
|-- api/                       # The FastAPI web server.
|   |-- app.py                 # The main API file (2587 lines, very large).
|   |-- security.py            # API-level security (JWT, API keys).
|   |-- settings_validation.py # Settings validation logic.
|   |-- migration_routes.py    # Migration API routes.
|   |-- routers/               # Split route files.
|   |   |-- chat.py                # /chat endpoints.
|   |   |-- ingest.py              # /ingest endpoints.
|   |   |-- documents.py           # /documents endpoints.
|   |   |-- metrics.py             # /metrics endpoints.
|   |   |-- settings.py            # /settings endpoints.
|   |   |-- perspectives.py        # /perspectives endpoints.
|   |   |-- backup.py              # /backup endpoints.
|   |   |-- general.py             # General routes.
|   |-- middleware/             # Request middleware.
|   |-- validators/            # Input validation.
|   |-- services/              # Service layer.
|   |-- core/                  # API core utilities.
|
|-- frontend-v2/               # The browser frontend (TypeScript + Vite).
|   |-- index.html             # HTML entry point.
|   |-- package.json           # Node.js dependencies.
|   |-- vite.config.ts         # Vite build configuration.
|   |-- tsconfig.json          # TypeScript configuration.
|   |-- src/
|   |   |-- main.ts                # Frontend entry point (18 KB).
|   |   |-- components/            # UI components (17 files).
|   |   |   |-- alp-chat.ts            # Chat panel.
|   |   |   |-- alp-input.ts           # User input box.
|   |   |   |-- alp-message.ts         # Message display.
|   |   |   |-- alp-header.ts          # Page header.
|   |   |   |-- alp-menu.ts            # Side menu.
|   |   |   |-- alp-modal.ts           # Modal dialogs.
|   |   |   |-- alp-universal-ingest.ts # File upload panel (33 KB, largest).
|   |   |   |-- alp-youtube-input.ts   # YouTube URL input.
|   |   |   |-- alp-reasoning.ts       # Reasoning display.
|   |   |   |-- alp-source-verification.ts # Source verification.
|   |   |   |-- alp-trust-metrics.ts   # Trust score display.
|   |   |   |-- alp-perspectives-panel.ts # Perspective analysis panel.
|   |   |   |-- alp-domain-manager.ts  # Domain management.
|   |   |   |-- alp-confidence-bar.ts  # Confidence bar.
|   |   |   |-- alp-conflict-card.ts   # Conflict display card.
|   |   |   |-- alp-persona-selector.ts # Persona picker.
|   |   |   |-- base.ts               # Base component class.
|   |   |-- core/                  # Frontend core modules.
|   |   |   |-- router.ts             # Client-side routing.
|   |   |   |-- websocket-manager.ts   # WebSocket connection (24 KB).
|   |   |   |-- types.ts              # Type definitions.
|   |   |   |-- settings-schema.ts    # Settings schema.
|   |   |   |-- settings-conflict.ts  # Settings conflict handling.
|   |   |   |-- api/                  # API client.
|   |   |   |-- chat/                 # Chat logic.
|   |   |   |-- events/              # Event system.
|   |   |   |-- performance/         # Performance tracking.
|   |   |   |-- security/            # Frontend security.
|   |   |   |-- services/            # Service layer.
|   |   |   |-- settings/            # Settings management.
|   |   |   |-- state/               # State management.
|   |   |   |-- types/               # Extra type files.
|   |   |   |-- utils/               # Utility functions (11 files).
|   |   |-- design-system/        # Design tokens and styles.
|   |   |-- views/                # Page views.
|   |   |-- testing/              # Test utilities.
|   |-- tests/                 # Frontend unit tests.
|   |-- e2e/                   # End-to-end browser tests.
|
|-- tests/                     # Backend tests.
|   |-- unit/                  # Unit tests (49 files).
|   |-- integration/           # Integration tests.
|   |-- e2e/                   # End-to-end tests.
|   |-- learning/              # Tests for the learning module.
|   |-- fixtures/              # Test data.
|   |-- test_documents/        # Sample PDFs for testing.
|
|-- scripts/                   # Helper scripts.
|   |-- generate_api_key.py    # Make a new API key.
|   |-- run_tuning_test.py     # Run performance tests.
|   |-- setup_production.sh    # Production setup.
|   |-- health_check.sh        # Check if system is healthy.
|   |-- backup.sh              # Backup script.
|
|-- data/                      # Runtime data.
|   |-- new_books/             # Drop PDFs here to process them.
|   |-- chroma_db/             # ChromaDB storage (vector database).
|   |-- backups/               # Encrypted backups.
|
|-- docs/                      # Documentation (169 files).
|-- logs/                      # Log files.
|-- config/                    # Extra configuration files.
```

---

## 5. Backend -- Python Side

### 5.1 Entry Point: main.py

The file `main.py` has a class called `ALPApplication`. When you run `alp` from the terminal, this is what starts.

**What it does, step by step:**

1. `__init__` -- Sets up empty state.
2. `initialize` -- Loads config from `config.yaml`, sets up logging, creates the security manager.
3. `handle_first_run` -- If no password file exists, asks user to set a master password.
4. `authenticate_user` -- Checks the master password before letting user in.
5. `run_main_loop` -- Shows a menu. The user picks what to do (ingest, chat, audit, etc.).
6. `run` -- Calls the above steps in order.

The `main` function at the bottom also handles command-line flags like `--api`, `--ingest-only`, `--status`, and `--backup`.

### 5.2 Chat Engine: src/chat.py and src/chat_engine.py

There are **two versions** of the chat engine:

- `src/chat.py` -- The original, longer version (1114 lines). Has everything in one file.
- `src/chat_engine.py` -- The refactored version (705 lines). Uses the `Retriever` and `Generator` components from `src/core/`.

Both have a class called `ChatEngine`. The refactored one is cleaner but both exist side by side. **This is tech debt.**

**The RAG pipeline has 5 steps:**

1. **Retrieve** -- Search ChromaDB for the chunks most similar to the question. Uses `retrieve_context()`.
2. **Filter** -- Remove chunks that are not really relevant. Uses `filter_retrieved_chunks()`. This is the "Truth Filter" that prevents fake citations.
3. **Format Context** -- Combine the good chunks into one text block. Uses `format_context()`.
4. **Build Prompt** -- Create the full prompt for the AI: system instructions + context + question. Uses `build_prompt()`.
5. **Generate** -- Send the prompt to the LLM and get the answer. Uses `generate_answer()`.

The main public method is `ask_question(question)`. It returns a dictionary with:

- `answer` -- The text answer.
- `sources` -- List of source documents with page numbers.
- `chunks_used` -- How many chunks were used.
- `success` -- True or False.

**Special modes:**

- **CLARA deep retrieval** (`retrieve_deep`): For complex questions that need information from many pages, it searches a second ChromaDB collection called `alp_deep_knowledge_base`. This collection has compressed "memory tokens" instead of raw chunks.
- **Hierarchical retrieval** (`retrieve_hierarchical`): A two-step search. First, find the most relevant pages/files (parents). Then, find specific chunks inside those pages (children). Reduces noise.
- **Multi-perspective** (`ask_question_with_perspectives` in `chat_engine.py`): Groups chunks by perspective (pro, con, neutral), detects conflicts between sources, and gives a synthesis answer.

### 5.3 Ingestion Pipeline: src/ingestion/

This is where documents get processed. The pipeline was refactored from one big file into separate modules.

**The pipeline flow:**

```
PDF file --> PDFProcessor --> raw text
raw text --> TextChunker --> small chunks (500 chars each)
chunks --> EmbeddingGenerator --> math vectors (384 dimensions)
vectors --> ChromaDBManager --> stored in database
```

**Each module:**

| Module | File | What It Does |
|--------|------|-------------|
| PDFProcessor | `pdf_processor.py` | Reads PDF files using PyMuPDF. Gets text, page numbers, metadata. |
| TextChunker | `text_chunker.py` | Splits long text into pieces. Default: 500 characters with 50 overlap. |
| EmbeddingGenerator | `embedding_generator.py` | Turns text into vectors using `all-MiniLM-L6-v2` model. |
| ChromaDBManager | `chromadb_manager.py` | Talks to ChromaDB. Stores vectors, handles collections. |
| IngestionPipeline | `pipeline.py` | Orchestrates the full flow. Handles batch processing. |
| AsyncPipeline | `async_pipeline.py` | Async version for parallel document processing. |
| VisionLoader | `vision_loader.py` | Basic PDF vision processing. |
| EnhancedVisionLoader | `enhanced_vision_loader.py` | Advanced OCR using MinerU or DeepSeek. |
| AudioLoader | `audio_loader.py` | Transcribes audio/video files using Whisper. Supports YouTube URLs. |
| CodeLoader | `code_loader.py` | Ingests source code files (.py, .js, .ts, .java, .md). |

**The `UniversalLoader`** (in `pipeline.py`) decides which loader to use based on file type. It is the single entry point for all formats.

**The `CLARADeepCompressor`** (in `pipeline.py`) takes chunks and compresses them into "memory tokens" for the deep collection. This helps with very long documents (50+ pages).

**Duplicate detection:** Before processing any file, the system computes a SHA256 hash. If the hash already exists in the database, the file is skipped.

### 5.4 Business Logic: src/business_logic.py

The class `ALPBusinessLogic` is the middle layer between the CLI and the core modules. It has these main methods:

| Method | What It Does |
|--------|-------------|
| `ingest_documents` | Finds PDFs in `data/new_books/`, runs the pipeline, handles errors. |
| `chat_with_knowledge_base` | Starts interactive Q&A loop. Sends questions to `ChatEngine`. |
| `run_audit` | Picks a document and checks if the system stored it correctly. |
| `create_backup` | Makes an encrypted backup of the database. |
| `show_dashboard` | Shows system health, latency, storage stats in a Rich table. |
| `auto_pilot_ingestion` | After ingesting docs, automatically checks understanding. |

### 5.5 Security: src/security.py

The `SecurityManager` class handles:

- **Password hashing** with bcrypt (not plain text, never).
- **Password strength validation** (min 8 chars, uppercase, lowercase, digits).
- **Login rate limiting** (max 3 attempts, then 300 second lockout).
- **Audit logging** (every login attempt, password change, and security event gets logged).
- **Backup encryption** with Fernet symmetric encryption.
- **File encryption/decryption** for secure backups.

The password hash is stored in `data/.password_hash`. The audit log goes to `logs/security_audit.log`.

---

## 6. API Layer -- FastAPI

The API lives in `api/app.py`. This is a **very large file** (2587 lines). It has both the app setup and many endpoint handlers. There are also separate route files in `api/routers/`.

### Key Endpoints

| Method | Path | Auth | What It Does |
|--------|------|------|-------------|
| GET | `/` | No | API info and version. |
| GET | `/health` | No | Health check. Returns "healthy" or "unhealthy". |
| GET | `/status` | Yes | Full system status (model, device, doc count). |
| POST | `/chat` | Yes | Ask a question. Returns answer + sources. |
| POST | `/chat/batch` | Yes | Ask up to 10 questions at once. |
| POST | `/ingest` | Yes | Process documents from a directory. |
| GET | `/documents` | Yes | List all ingested documents. |
| POST | `/backup` | Yes | Create an encrypted backup. |
| GET | `/metrics` | Yes | Performance metrics. |
| GET/PUT | `/settings` | Yes | Read or update system settings. |
| POST | `/perspectives` | Yes | Multi-perspective analysis of a question. |

### Authentication

The API uses API key authentication. Send the key in the `X-API-Key` header. The key is checked against the value in `config.yaml` or the `ALP_API_KEY` environment variable.

### WebSocket

The frontend connects via WebSocket for real-time communication. The WebSocket manager is in `frontend-v2/src/core/websocket-manager.ts` (24 KB). The backend side is in `api/app.py`.

### CORS

CORS is configured to allow requests from:

- `http://localhost:3000`
- `http://127.0.0.1:3000`
- `http://localhost:3001`
- `http://127.0.0.1:3001`

If you change the frontend port, you must update `config.yaml` under `api.allowed_origins`.

### Application State

The `AppState` class holds:

- `config` -- The loaded configuration dictionary.
- `logger` -- The logger instance.
- `chat_engine` -- The ChatEngine instance (created lazily on first request).

---

## 7. Frontend -- TypeScript Side

**Location:** `frontend-v2/`
**Stack:** TypeScript, Vite, vanilla CSS (no framework like React)
**Runtime dependencies:** `marked` (markdown rendering), `prismjs` (code highlighting)

### Architecture

The frontend uses **vanilla Web Components** (custom elements). There is no React, Vue, or Angular. Each component is a TypeScript class that extends a `BaseComponent` (in `base.ts`).

The main entry point is `src/main.ts` (18 KB). It sets up the app, registers all components, and handles routing.

### Key Components

| Component | File | What It Shows |
|-----------|------|-------------|
| `alp-chat` | `alp-chat.ts` | The main chat interface. |
| `alp-input` | `alp-input.ts` | The text input area for questions. |
| `alp-message` | `alp-message.ts` | A single chat message (user or AI). |
| `alp-header` | `alp-header.ts` | The top bar of the page. |
| `alp-menu` | `alp-menu.ts` | The side navigation menu. |
| `alp-modal` | `alp-modal.ts` | Popup dialogs. |
| `alp-universal-ingest` | `alp-universal-ingest.ts` | File upload panel. Drag-and-drop + click. 33 KB -- the largest component. |
| `alp-youtube-input` | `alp-youtube-input.ts` | YouTube URL input for video transcription. |
| `alp-reasoning` | `alp-reasoning.ts` | Shows the AI's reasoning steps. |
| `alp-source-verification` | `alp-source-verification.ts` | Shows where the answer came from. |
| `alp-trust-metrics` | `alp-trust-metrics.ts` | Shows confidence scores. |
| `alp-perspectives-panel` | `alp-perspectives-panel.ts` | Multi-perspective analysis display. |
| `alp-domain-manager` | `alp-domain-manager.ts` | Manage knowledge domains. |
| `alp-confidence-bar` | `alp-confidence-bar.ts` | Visual confidence bar. |
| `alp-conflict-card` | `alp-conflict-card.ts` | Shows conflicts between sources. |
| `alp-persona-selector` | `alp-persona-selector.ts` | Pick an AI persona. |

### Core Modules

| Module | Path | What It Does |
|--------|------|-------------|
| Router | `core/router.ts` | Client-side page routing. |
| WebSocket Manager | `core/websocket-manager.ts` | Connects to backend WebSocket. Handles reconnection. |
| API Client | `core/api/` | Makes HTTP requests to the backend. |
| State Management | `core/state/` | Manages app-level state. |
| Settings | `core/settings/` | Settings UI state and validation. |
| Events | `core/events/` | Custom event bus for component communication. |
| Utils | `core/utils/` | Helper functions (11 files). |

### Running the Frontend

```bash
cd frontend-v2
npm install
npm run dev      # Start dev server
npm run build    # Build for production
npm run test     # Run unit tests
npm run lint     # Check code style
```

---

## 8. Configuration

Everything is controlled by `config.yaml` in the project root. Here are the important sections:

### System and Paths

```yaml
project:
  name: ALP
  version: 4.0.0

paths:
  data_folder: ./data
  chroma_db_path: ./data/chroma_db
  new_books_folder: ./data/new_books
```

### Model Settings

```yaml
model:
  llm_model_name: microsoft/DialoGPT-medium    # The AI brain
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2  # The encoder
  embedding_device: cpu                          # "cpu" or "cuda"
```

The default LLM is `DialoGPT-medium`. For better answers, switch to `meta-llama/Meta-Llama-3-8B-Instruct` (needs GPU).

### RAG Settings

```yaml
rag:
  retrieval_top_k: 5              # How many chunks to retrieve
  similarity_threshold: 0.7       # Minimum similarity score (0 to 1)
  strict_mode: true               # Only answer from your documents
  include_citations: true         # Show source file and page

text_processing:
  chunk_size: 500                 # Characters per chunk
  chunk_overlap: 50               # Overlap between chunks
```

### CLARA Deep Context

```yaml
clara:
  enabled: true
  deep_collection_name: alp_deep_knowledge_base
  compression_threshold: 4096     # When to use compression
  max_context_length: 10000       # Max context for deep mode
```

### Hierarchical Retrieval (PageIndex)

```yaml
pageindex:
  enabled: true
  top_k_parents: 5       # How many pages to find first
  top_k_children: 10     # How many chunks from those pages
  fallback_to_flat: true # Fall back if no parent data
```

### Vision and Audio

```yaml
universal_ingestion:
  vision:
    primary_loader: "mineru"       # Options: mineru, deepseek, marker, auto
  audio:
    whisper_model: base            # Options: tiny, base, small, medium, large
```

### Security

```yaml
security:
  max_login_attempts: 3
  lockout_duration_seconds: 300
  backup_encryption_enabled: true
  require_authentication: true
```

### API

```yaml
api:
  api_key: sk-alp-...             # Change this! Use env variable in production.
  host: 0.0.0.0
  port: 8000
  allowed_origins:
    - http://localhost:3000
    - http://localhost:3001
```

---

## 9. Data Flow -- How a Question Gets Answered

Here is exactly what happens when a user asks "What is machine learning?" through the API:

```
1. User sends POST /chat with { "query": "What is machine learning?" }
   |
2. api/app.py: chat_endpoint() runs
   |
3. API key is checked (X-API-Key header)
   |
4. ChatEngine.ask_question("What is machine learning?") is called
   |
5. ChatEngine checks: should it use deep mode? (looks for complex keywords)
   |  -> If simple question: use standard retrieval
   |  -> If complex question: use CLARA deep retrieval
   |
6. Standard retrieval path:
   |  a. The question is turned into a vector (384 numbers)
   |  b. ChromaDB searches for the 5 most similar chunks (cosine distance)
   |  c. Chunks below 0.7 similarity are removed
   |  d. Truth Filter checks each chunk for real relevance (keyword + semantic)
   |
7. format_context() joins the good chunks into one block of text
   |
8. build_prompt() creates the full prompt:
   |  "You are a helpful assistant. Answer ONLY from the context below.
   |   If the answer is not in the context, say 'I don't know.'
   |   Context: [chunks here]
   |   Question: What is machine learning?
   |   Answer:"
   |
9. The LLM model generates the answer text
   |
10. Sources are collected (file name, page number) from chunk metadata
   |
11. Response is returned:
    {
      "question": "What is machine learning?",
      "answer": "Based on your documents, machine learning is...",
      "sources": [{"file": "ml_book.pdf", "page": 12}],
      "metadata": {"chunks_used": 3, "retrieval_time": 0.5}
    }
```

---

## 10. Data Flow -- How a Document Gets Eaten

Here is exactly what happens when a user uploads a PDF:

```
1. PDF file is placed in data/new_books/
   (or uploaded via API POST /ingest, or drag-dropped in the frontend)
   |
2. IngestionPipeline finds the file
   |
3. SHA256 hash of the file is calculated
   |  -> If hash exists in database: skip (duplicate)
   |  -> If hash is new: continue
   |
4. UniversalLoader decides which loader to use:
   |  -> .pdf -> PDFProcessor (or VisionLoader for scanned PDFs)
   |  -> .mp3, .wav -> AudioLoader (Whisper transcription)
   |  -> .mp4, .mkv -> AudioLoader (extract audio, then transcribe)
   |  -> .py, .js -> CodeLoader
   |  -> YouTube URL -> AudioLoader (download + transcribe)
   |
5. PDFProcessor reads the PDF using PyMuPDF:
   |  -> Extracts text from each page
   |  -> Records page numbers and file name as metadata
   |
6. TextChunker splits the text:
   |  -> Uses RecursiveCharacterTextSplitter from LangChain
   |  -> 500 characters per chunk, 50 character overlap
   |  -> Each chunk keeps its metadata (file, page, position)
   |
7. EmbeddingGenerator creates vectors:
   |  -> Uses all-MiniLM-L6-v2 model (384-dimension vectors)
   |  -> Processes in batches of 32 for speed
   |
8. ChromaDBManager stores everything:
   |  -> Collection name: "alp_knowledge_base"
   |  -> Each entry has: vector, text, metadata (file, page, hash)
   |
9. If CLARA is enabled:
   |  -> CLARADeepCompressor takes chunks from long documents
   |  -> Compresses them into "memory tokens" (256 chars each)
   |  -> Stores in a second collection: "alp_deep_knowledge_base"
   |
10. After ingestion, auto-pilot runs (if enabled):
    -> Asks simple questions about the new document
    -> Checks if the answers are correct
    -> Logs the confidence score
```

---

## 11. Security System

The security system has multiple layers:

### Password System

- Master password is set on first run.
- Password hash is stored in `data/.password_hash` (bcrypt).
- Password must be 8+ characters with uppercase, lowercase, and digits.
- After 3 wrong attempts, the system locks for 5 minutes.

### API Security

- All API endpoints (except `/` and `/health`) need an API key.
- The key goes in the `X-API-Key` header.
- Default key is in `config.yaml`. In production, use the `ALP_API_KEY` environment variable.

### Backup Encryption

- Backups are encrypted with Fernet (symmetric encryption from the `cryptography` library).
- The encryption key is derived from the master password using SHA256.

### Audit Logging

- Every security event goes to `logs/security_audit.log`.
- Events: login_success, login_failure, password_change, lockout, api_access.

### What Is Missing

- No HTTPS by default (need to add TLS).
- No JWT tokens for session management in the web frontend.
- CORS allows all methods and headers (`*`), which is too open for production.
- The API key in `config.yaml` is committed to the repo. This is a security problem.

---

## 12. Learning System

The learning system (`src/learning/`) makes ALP smarter over time. Instead of just answering questions from a fixed set of documents, it can discover and learn new content.

### How It Works

```
User sets a Learning Goal
    |
    v
GoalDecomposer breaks it into sub-goals
    |
    v
SourceManager finds approved content sources
    |
    v
QueueManager creates processing jobs
    |
    v
LearningProcessor processes each job:
  -> WebScraper gets web pages
  -> AudioDownloader + WhisperTranscriber handle audio/video
  -> ActionableExtractor pulls out key insights
    |
    v
Content goes through the normal ingestion pipeline
    |
    v
LearningEvaluator tests understanding with benchmark questions
```

### Key Models (from `models.py`)

| Model | What It Represents |
|-------|-------------------|
| `Goal` | A learning goal with status, deadline, and domains. |
| `GoalDecomposition` | A big goal split into smaller steps. |
| `ApprovedSource` | A content source the user has approved (website, channel, etc.). |
| `DiscoveredResource` | A piece of content found by the system. |
| `ProcessingJob` | A job to process a discovered resource. |
| `LearnedResource` | A resource that was fully processed and embedded. |
| `EvaluationSession` | A test session to check if learning was successful. |
| `BenchmarkQuestion` | A question used to test understanding. |

### What Is The State?

The learning module has a lot of code (10+ files, each 15-30 KB) but is still in an **early stage**. The models and engines exist but the full integration with the CLI and API is not complete.

---

## 13. Perspective System

The perspective system (`src/perspective/`) adds critical thinking to ALP. Instead of just giving one answer, it can show different viewpoints.

### Components

| Component | What It Does |
|-----------|-------------|
| `PerspectiveExtractor` | Takes chunks and classifies each as "pro", "con", or "neutral" using the LLM. |
| `ConfidenceCalculator` | Gives a confidence score based on vector similarity, source type, and other signals. No LLM needed -- purely math. |
| `ConflictDetector` | Finds contradictions between chunks. Uses semantic clustering and then LLM verification. |
| `DomainRegistry` | Manages domain-specific settings (what counts as a good source in "medicine" vs "finance"). |
| `PerspectivePipelineIntegration` | Plugs into the ingestion pipeline to add perspective metadata to each chunk. |

### How It Connects

When you call `ask_question_with_perspectives()` on the ChatEngine:

1. Chunks are retrieved normally.
2. Each chunk is classified by perspective (pro/con/neutral).
3. Conflicts are detected.
4. A synthesis prompt is built that shows all perspectives.
5. The LLM writes a balanced answer.

---

## 14. Analytics and Performance

**File:** `src/analytics.py` (956 lines)

The `AnalyticsEngine` class is "The Speedometer". It measures:

- **System health**: CPU usage, RAM usage, disk space, database size.
- **Database stats**: How many documents, how many chunks, total vector count.
- **CLARA stats**: Deep collection size, compression ratio.
- **Latency**: How fast is retrieval? How fast is generation?
- **Vulnerabilities**: Warns if retrieval is too slow or generation takes too long.

**Performance tuning** (`src/performance_tuner.py`) can test different chunk sizes and token limits to find the best settings for your hardware.

**Tuning settings** are in `config.yaml` under `tuning:`.

---

## 15. Testing

### Backend Tests

| Location | What It Tests |
|----------|-------------|
| `tests/unit/` | 49 test files. Unit tests for individual functions. |
| `tests/integration/` | Tests that check multiple modules together. |
| `tests/e2e/` | End-to-end tests that run the full system. |
| `tests/learning/` | Tests for the learning module. |
| `tests/test_security.py` | Security-specific tests. |
| `tests/test_input_validation.py` | Input validation tests. |

**Run backend tests:**

```bash
pytest                              # All tests
pytest --cov=src --cov-report=html  # With coverage report
pytest tests/unit/                  # Only unit tests
```

### Frontend Tests

| Location | Tool |
|----------|------|
| `frontend-v2/tests/` | Vitest |
| `frontend-v2/e2e/` | Playwright |

**Run frontend tests:**

```bash
cd frontend-v2
npm run test                # Unit tests
npm run test:coverage       # With coverage
```

---

## 16. Docker and Deployment

### Docker Compose

The `docker-compose.yml` runs two services:

| Service | Port | What |
|---------|------|------|
| `alp-api` | 8000 | The FastAPI backend. |
| `alp-frontend` | 3000 | The Vite frontend. |

```bash
docker-compose up -d         # Start both
docker-compose down          # Stop both
docker-compose logs -f       # See all logs
```

### Production Docker

Use `docker-compose.prod.yml` for production. It has more security, resource limits, and health checks.

### Data Persistence

Volumes mount `./data` and `./logs` so your database and logs survive container restarts.

---

## 17. Known Problems and Debt

These are the things that need fixing. A new developer should know about them.

### Code Duplication

1. **Two chat engines**: `src/chat.py` (1114 lines) and `src/chat_engine.py` (705 lines) do the same job. The refactored version delegates to components. The old one does everything itself. Pick one and remove the other.

2. **api/app.py is too large**: 2587 lines in one file. The route files in `api/routers/` exist but `app.py` still has many endpoints directly. Finish the refactoring.

3. **Duplicate data classes**: `ProcessingResult` is defined in both `src/ingest.py` and `src/ingestion/pipeline.py`.

### Security Issues

1. **API key in config.yaml**: The default API key is committed to the repository. This is a hard-coded secret. It should only come from environment variables.

2. **CORS too open**: `allow_methods=["*"]` and `allow_headers=["*"]` in production is not safe.

3. **No HTTPS**: The server runs on plain HTTP. Need TLS for production.

### Architecture Issues

1. **No dependency injection**: The code creates instances directly. This makes testing harder.

2. **No database migration system**: No Alembic or similar tool. Schema changes could break things.

3. **Mixed async/sync**: Some code is async, some is sync. The `generate_answer` method wraps async in sync. This can cause problems.

4. **Large components**: `alp-universal-ingest.ts` is 33 KB. `alp-menu.ts` is 23 KB. These should be split into smaller pieces.

### Incomplete Features

1. **Learning system**: Has a lot of code but is not fully integrated. The CLI for it exists but the API routes are limited.

2. **WebSocket**: The WebSocket manager on the frontend is 24 KB but the backend WebSocket support is minimal.

3. **Persona system**: The `personas/` directory exists but is mostly empty.

---

## 18. Where To Push Next

If you want to take this project further, here are the highest-impact things to do, ordered by priority:

### Priority 1: Fix What Is Broken

- [ ] Remove the duplicate chat engine. Keep `chat_engine.py`, delete `chat.py`.
- [ ] Move all endpoints from `api/app.py` into `api/routers/`. Make `app.py` only do setup.
- [ ] Remove the hardcoded API key from `config.yaml`. Only use environment variables.
- [ ] Fix CORS settings for production.
- [ ] Add HTTPS support.

### Priority 2: Improve Core Quality

- [ ] Add type hints everywhere. Run `mypy --strict` and fix all errors.
- [ ] Increase test coverage. Target: 80% for `src/` and `api/`.
- [ ] Add database migration system (Alembic).
- [ ] Add proper logging structure (structured JSON logs for production).
- [ ] Add error tracking (Sentry or similar).

### Priority 3: Ship New Features

- [ ] Finish the learning system integration. Connect it to the API and frontend.
- [ ] Add real WebSocket support for streaming answers token by token.
- [ ] Add multi-user support (right now it is single-user).
- [ ] Add a proper settings page in the frontend that writes to `config.yaml`.
- [ ] Add document management in the frontend (list, delete, re-process documents).

### Priority 4: Scale

- [ ] Replace ChromaDB with a more scalable vector database (Qdrant, Milvus, or Weaviate).
- [ ] Add support for larger LLMs (through Ollama, vLLM, or llama.cpp server).
- [ ] Add caching layer (Redis) for frequent queries.
- [ ] Add CI/CD pipeline (GitHub Actions).
- [ ] Add proper monitoring (Prometheus + Grafana).

---

## Glossary

| Term | Meaning |
|------|---------|
| RAG | Retrieval-Augmented Generation. Get relevant text first, then use it to generate an answer. |
| ChromaDB | A vector database. Stores text as math vectors for similarity search. |
| Embedding | A math vector (list of numbers) that represents the meaning of text. |
| Chunk | A small piece of text (about 500 characters) from a larger document. |
| LLM | Large Language Model. The AI that generates text (like DialoGPT or Llama 3). |
| CLARA | The deep context system. Compresses long documents into memory tokens. |
| PageIndex | Hierarchical retrieval. Finds pages first, then chunks inside those pages. |
| Fernet | A symmetric encryption method from the Python `cryptography` library. |
| bcrypt | A password hashing algorithm. Slow on purpose to prevent brute force attacks. |
| PyMuPDF | A Python library for reading PDF files. Also called `fitz`. |
| Whisper | An AI model by OpenAI that turns audio into text. |
| MinerU | A tool for high-accuracy document parsing with layout preservation. |
| Vite | A fast JavaScript build tool for frontend development. |
| FastAPI | A Python web framework for building APIs. |
| WebSocket | A protocol for real-time two-way communication between browser and server. |

---

*Last updated: February 26, 2026*
*Generated by reading every file in the project.*
