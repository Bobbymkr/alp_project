# Backend Architecture Overview

This document explains the backend architecture of ALP (Autonomous Learning Partner).

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, System Administrators

---

## Table of Contents

1. [Overview](#overview)
2. [System Components](#system-components)
3. [Data Flow](#data-flow)
4. [Configuration](#configuration)
5. [Module Dependencies](#module-dependencies)
6. [Quick Start for Developers](#quick-start-for-developers)
7. [Troubleshooting](#troubleshooting)

---

## Overview

ALP is a private RAG (Retrieval-Augmented Generation) system. It lets users upload documents and ask questions about them. The system finds relevant information and generates answers.

ALP runs completely offline. No data leaves the user's machine.

Key features:
- Document ingestion (PDF files)
- Chat interface (question answering)
- Vector storage (ChromaDB)
- Deep context retrieval (CLARA)
- Security features (encryption, authentication)

---

## System Components

ALP has five main components.

### 1. Ingestion System

The ingestion system processes documents and stores them for retrieval.

Files involved:
- src/ingest.py - Main entry point
- src/ingestion/pipeline.py - Processing pipeline
- src/ingestion/pdf_processor.py - PDF text extraction
- src/ingestion/text_chunker.py - Text splitting
- src/ingestion/embedding_generator.py - Vector creation
- src/ingestion/chromadb_manager.py - Vector storage

The ingestion system accepts:
- PDF files (standard and vision-based)
- YouTube videos (audio extraction)
- Audio files (MP3, WAV, M4A)
- Video files (MP4, AVI, MKV)

### 2. Chat System

The chat system answers user questions using RAG.

Files involved:
- src/chat.py - Main chat engine
- src/chat/engine.py - RAG implementation
- src/retriever/ - Retrieval components

The chat system:
- Takes a user question
- Converts question to vector
- Finds similar text chunks
- Builds a prompt with context
- Generates an answer
- Returns answer with sources

### 3. Business Logic

The business logic module handles all main operations.

File: src/business_logic.py

Main functions:
- ingest_documents() - Process documents
- chat_with_knowledge_base() - Answer questions
- run_audit() - Check document accuracy
- create_backup() - Backup database
- show_dashboard() - Display system status
- auto_pilot_ingestion() - Auto-verify new documents

### 4. Security System

The security system handles authentication and encryption.

File: src/security.py

Features:
- Password hashing (bcrypt)
- API key management
- Backup encryption
- Login rate limiting
- Audit logging

### 5. Analytics System

The analytics system monitors system health.

File: src/analytics.py

Metrics provided:
- System memory usage
- CPU usage
- Database size
- Document count
- Response times
- Model status

---

## Data Flow

### Document Ingestion Flow

```
1. User places PDF in data/new_books/
2. System detects new file
3. PDF text is extracted
4. Text is split into chunks
5. Chunks are converted to vectors
6. Vectors stored in ChromaDB
7. Metadata is saved
8. Auto-pilot verifies ingestion
```

Step details:

**Step 1: PDF Extraction**
- Uses PyMuPDF for standard PDFs
- Uses VisionPDFLoader for complex layouts
- Extracts text and metadata

**Step 2: Chunking**
- Default chunk size: 500 characters
- Default overlap: 50 characters
- Separators: newlines, sentences, words

**Step 3: Embedding**
- Model: sentence-transformers/all-MiniLM-L6-v2
- Runs on CPU by default
- GPU support available

**Step 4: Storage**
- ChromaDB persistent storage
- Collection: alp_knowledge_base
- Distance metric: cosine

### Chat Query Flow

```
1. User submits question
2. Question is converted to vector
3. Similar chunks are retrieved
4. Prompt is built with context
5. LLM generates answer
6. Sources are added
7. Response returned to user
```

Step details:

**Step 1: Query Embedding**
- Uses same embedding model as ingestion
- Creates vector from question

**Step 2: Retrieval**
- Searches ChromaDB for similar chunks
- Default: top 5 results
- Similarity threshold: 0.7

**Step 3: Prompt Building**
- Context from retrieved chunks
- Anti-hallucination prompt
- Source citation instructions

**Step 4: Generation**
- LLM: meta-llama/Meta-Llama-3-8B-Instruct
- Temperature: 0.1 (deterministic)
- Max tokens: 512

### Auto-Pilot Verification Flow

```
1. New document is ingested
2. System generates test questions
3. Questions are asked to chat engine
4. Answers are compared to source
5. Score is calculated
6. Results saved to logs/
```

---

## Configuration

ALP uses three levels of configuration.

### Level 1: config.yaml

Main configuration file. Located at project root.

Example structure:
```yaml
model:
  llm_model_name: meta-llama/Meta-Llama-3-8B-Instruct
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2
  embedding_device: cpu

chromadb:
  collection_name: alp_knowledge_base
  persist_directory: data/chroma_db

text_processing:
  chunk_size: 500
  chunk_overlap: 50

rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
```

### Level 2: Environment Variables

Environment variables override config.yaml.

Common variables:
```bash
export ALP_API_KEY=your-api-key
export ALP_MODEL_PATH=/path/to/model
export ALP_EMBEDDING_DEVICE=cuda
export ALP_LOG_LEVEL=DEBUG
```

### Level 3: Defaults

If not set in config or environment, defaults are used.

Defaults are defined in:
- src/defaults.py
- src/config.py

---

## Module Dependencies

### Import Structure

```
main.py
  -> src/cli.py
      -> src/business_logic.py
          -> src/ingest.py
          -> src/chat.py
          -> src/analytics.py
          -> src/security.py

start_api.py (FastAPI)
  -> api/app.py
      -> src/ingest.py
      -> src/chat.py
      -> src/utils.py
```

### Key Imports

```python
# Core imports
from src.ingest import IngestionOrchestrator
from src.chat import create_chat_engine
from src.business_logic import ALPBusinessLogic
from src.security import SecurityManager
from src.analytics import AnalyticsEngine
from src.utils import load_config, setup_logging

# External libraries
import chromadb
import langchain
from sentence_transformers import SentenceTransformer
import fitz  # PyMuPDF
from fastapi import FastAPI
import uvicorn
```

### Dependency Graph

```
PyMuPDF (fitz)
  -> Extract PDF text

sentence-transformers
  -> Generate embeddings

chromadb
  -> Store and retrieve vectors

langchain
  -> LLM integration

fastapi
  -> Web API

rich
  -> CLI formatting

bcrypt
  -> Password hashing
```

---

## Quick Start for Developers

### Step 1: Clone Repository

```bash
git clone https://github.com/Bobbymkr/alp.git
cd alp
```

### Step 2: Install Dependencies

```bash
pip install -e .
pip install -e ".[dev]"
```

### Step 3: Configure

```bash
cp config.yaml.example config.yaml
# Edit config.yaml with your settings
```

### Step 4: Run Tests

```bash
pytest tests/
pytest tests/ --cov=src
```

### Step 5: Run Development Server

```bash
python main.py
```

### Step 6: Run API Server

```bash
alp-api
# Or: uvicorn api.app:app --host 0.0.0.0 --port 8000
```

### Run Specific Tests

```bash
# Test ingestion only
pytest tests/test_ingest.py

# Test chat only
pytest tests/test_chat.py

# Test security
pytest tests/test_security.py
```

---

## Troubleshooting

### Issue: Import Errors

**Problem:** Cannot import src modules.

**Solution:** Add project root to PYTHONPATH.

```bash
export PYTHONPATH=$PWD:$PYTHONPATH
```

Or add to .env:
```
PYTHONPATH=/path/to/alp
```

### Issue: ChromaDB Connection Failed

**Problem:** Cannot connect to ChromaDB.

**Solution:** Check if data directory exists.

```bash
ls -la data/chroma_db/
```

If directory is missing, run ingestion first:
```bash
python main.py
# Select option 1 to ingest documents
```

### Issue: Model Not Found

**Problem:** LLM model download fails.

**Solution:** Set HF_TOKEN environment variable.

```bash
export HF_TOKEN=your-huggingface-token
```

Or download model manually:
```bash
huggingface-cli download meta-llama/Meta-Llama-3-8B-Instruct
```

### Issue: Out of Memory

**Problem:** System runs out of RAM.

**Solution 1:** Use CPU instead of GPU.

```yaml
model:
  embedding_device: cpu
```

**Solution 2:** Reduce batch size.

```yaml
performance:
  batch_size: 8
```

**Solution 3:** Use smaller model.

```yaml
model:
  llm_model_name: TinyLlama/TinyLlama-1.1B-Chat-v1.0
```

### Issue: Slow Performance

**Problem:** Queries take too long.

**Solution 1:** Check hardware.

```python
from src.analytics import get_system_health
health = get_system_health("config.yaml", logger)
print(health)
```

**Solution 2:** Tune chunk size.

```yaml
text_processing:
  chunk_size: 256  # Smaller chunks = faster retrieval
```

**Solution 3:** Enable GPU if available.

```yaml
model:
  embedding_device: cuda
```

### Issue: No Documents Found

**Problem:** Chat returns "no knowledge base found".

**Solution:** Ingest documents first.

```bash
# Option 1: Use CLI
python main.py
# Select option 1

# Option 2: Use API
curl -X POST "http://localhost:8000/ingest" \
  -H "X-API-Key: your-key"
```

### Issue: API Authentication Fails

**Problem:** API returns 401 or 403.

**Solution:** Check API key.

```bash
# Set environment variable
export ALP_API_KEY=sk-alp-your-key

# Or add to config.yaml
api:
  api_key: sk-alp-your-key
```

---

## Version Notes

| Version | Date | Changes |
|---------|------|---------|
| 4.0.0 | Feb 2025 | Added CLARA deep context. Added vision ingestion. |
| 3.0.0 | Jan 2025 | Added FastAPI. Added batch processing. |
| 2.0.0 | Dec 2024 | Added ChromaDB. Added security features. |
| 1.0.0 | Nov 2024 | Initial release. |

---

## Related Documents

- [RAG Pipeline Deep Dive](rag-pipeline.md) - How retrieval and generation work
- [CLARA Deep Context System](clara-system.md) - Deep context retrieval
- [Configuration Reference](../configuration/README.md) - All config options
- [API Documentation](../interfaces/api-reference.md) - REST API reference
- [User Guide](../USER_GUIDE.md) - End-user documentation
