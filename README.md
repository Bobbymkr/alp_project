# ALP - Autonomous Learning Partner

<div align="center">

![ALP Logo](https://img.shields.io/badge/ALP-Autonomous%20Learning%20Partner-blue?style=for-the-badge)
![Version](https://img.shields.io/badge/version-4.1.0-green?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-purple?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.8%2B-blue?style=for-the-badge&logo=python)

**A developing local-first research-assistant/RAG prototype with default local-only privacy guards, ChromaDB vector retrieval with three-way query routing, and experimental multi-perspective/graph components.**

![Status: Prototype](https://img.shields.io/badge/Status-Prototype%20%2F%20In%20Development-yellow?style=for-the-badge)
[![Code: 8,000+ lines](https://img.shields.io/badge/Python%20Code-8%2C000%2B%20lines-blue?style=for-the-badge)](src/)
[![CI](https://github.com/Bobbymkr/alp_project/actions/workflows/ci.yml/badge.svg)](https://github.com/Bobbymkr/alp_project/actions/workflows/ci.yml)

---

## Project Status & Current Limitations

This repository is an active prototype under development — not a production-hardened release. Known boundaries in the current code:

- **Privacy mode:** Local-only policy defaults to enabled (`src/runtime_policy.py`), with guards on selected remote LLM/discovery paths. Optional remote modes exist, and dependency/model setup traffic sits outside code-level guards.
- **Graph lookup:** Three-way query routing falls back to ChromaDB vector search; the relational graph lookup in the active chat route currently returns an empty list (`src/retriever/graph_retriever.py`).
- **Confidence scoring:** Perspective confidence uses configurable weighted heuristics (`src/perspective/confidence.py`), not empirically calibrated correctness probabilities.
- **Cleanup status:** Temporary/source-file cleanup logs deletion errors without failing the `raw_content_deleted` status flag (`src/learning/learning_processor.py`).
- **Evaluation:** Local PDF testing with Ollama (Phi-3 Mini) has been run informally; formal accuracy, citation-fidelity, neutrality, and full test-coverage benchmarks remain unvalidated.

## Why ALP?

| Feature | ALP (current prototype) | Typical Solutions |
|---------|-------------------------|-------------------|
| Privacy | **Local-only by default** (optional remote modes) | Cloud-dependent |
| Source Citations | **Target design** (fidelity unvalidated) | Often Missing |
| Self-Hosted | **Yes** | Usually No |
| Cost | **Free / Open Source** | Subscription |

**Want a quick overview?** Check out [SHOWCASE.md](SHOWCASE.md) for a concise summary of what ALP can do.

**Need a quick reference?** See [QUICK_REFERENCE.md](QUICK_REFERENCE.md) for commands and endpoints.

[![Chat](https://img.shields.io/badge/Chat-CLI-orange?style=for-the-badge)](#cli-interface)
[![API](https://img.shields.io/badge/API-FastAPI-red?style=for-the-badge)](#api-interface)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue?style=for-the-badge&logo=docker)](#docker-deployment)

---

## Screenshots

*(Replace these placeholders with actual screenshots of your application before submitting)*

> **[ Placeholder: Screenshot of the main chat interface showing cited answers ]**

> **[ Placeholder: Screenshot of the 3-tier advisory panel (Evidence/Inferred/Unknown) ]**

> **[ Placeholder: Screenshot of the multi-perspective conflict view ]**

---

## Key Features

### **Privacy-First Architecture**

- **Local-Only Default Policy** - Selected remote LLM/discovery paths gated by runtime policy (optional remote modes exist; setup/dependency traffic is outside code guards)
- **Local AI Processing** - Supports running local models (e.g., Ollama / Phi-3 Mini) on your hardware
- **Encrypted Backups** - Encrypted backup support (not externally audited)
- **Secure Authentication** - bcrypt-based security with rate limiting

### **Advanced RAG System**

- **Source Citations (Target Design)** - Retrieval-backed citations returned with responses (end-to-end citation fidelity not yet formally benchmarked)
- **Smart Retrieval** - Semantic search with configurable similarity thresholds and vector fallback
- **Grounding & Abstention Intent** - Prompts and retrieval-gated abstention intended to reduce unsupported claims (not hallucination-free)
- **Hardware Adaptive** - GPU optimization with CPU fallback
- **Deep Context via CLARA** - Dual-collection architecture for 50+ page documents
- **Smart Context Routing** - Automatically chooses standard vs deep retrieval based on query complexity

### **Document Intelligence**

- **Multi-Format Support** - PDF processing with metadata extraction
- **Smart Chunking** - Intelligent text segmentation for optimal context
- **Duplicate Detection** - SHA256-based file hashing prevents reprocessing
- **Batch Processing** - Efficient handling of large document collections

### **Multi-Perspective Intelligence**

- **Perspective Extraction** - Automatically identifies pro/con/neutral viewpoints
- **Conflict Detection** - Finds opposing perspectives and debates
- **Confidence Scoring** - Configurable weighted heuristic scores (not empirically calibrated probabilities)
- **Domain Learning** - On-demand domain expertise with user approval
- **8 New API Endpoints** - `/chat/perspectives`, `/domains`, `/conflicts`, and domain management
- **Interactive UI Components** - Confidence bars, conflict cards, perspectives panel

### **PDF Benchmarking Suite**

- **Comprehensive Testing** - Benchmarks 7 PDF extraction tools for RAG applications
- **Key Metrics** - Evaluates text/table extraction, OCR accuracy, and Markdown conversion
- **Tools Tested** - MinerU, Zerox, Docling, Llama Parse, Marker, Unstructured, and Markitdown

---

## Quick Start

### Security Notice

**Before deploying to production:**

1. Replace default API key in `.env` file (see [Security Checklist](docs/SECURITY_CHECKLIST.md))
2. Generate secure SECRET_KEY: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
3. Configure HTTPS/TLS for production deployments
4. Review and complete [docs/SECURITY_CHECKLIST.md](docs/SECURITY_CHECKLIST.md)

### Prerequisites

- Python 3.8+
- 8GB+ RAM (16GB+ recommended for large document sets)
- Optional: NVIDIA GPU with CUDA for accelerated processing

### Installation

#### Option 1: Clone and Install

```bash
git clone https://github.com/Bobbymkr/alp_project.git
cd alp_project
pip install -e .
```

#### Option 2: Docker (Recommended)

```bash
git clone https://github.com/Bobbymkr/alp_project.git
cd alp_project
docker-compose up -d
```

#### Option 3: Development Setup

```bash
git clone https://github.com/Bobbymkr/alp_project.git
cd alp_project
pip install -e ".[dev]"
```

### First Run

```bash
# Initialize the system
alp

# Set up master password on first run
# Follow prompts to create secure password

# Add documents to data/new_books/
# They will be processed automatically

# Start asking questions!
```

---

## Usage

### How It Works - User Flow

*To view the user flow diagram, generate it with Graphviz:*

```bash
dot -Tsvg docs/diagrams/usage_flow.dot -o docs/diagrams/usage_flow.svg
```

### Generating Diagrams

To generate the SVG diagram from the .dot source:

```bash
# Using the provided script (recommended)
chmod +x scripts/generate_diagrams.sh
./scripts/generate_diagrams.sh

# Or manually with Graphviz
dot -Tsvg docs/diagrams/usage_flow.dot -o docs/diagrams/usage_flow.svg
```

### Step-by-Step Guide

1. **Start the System**

   ```bash
   alp
   ```

   *Creates password on first use*

2. **Add Your Documents**
   - Copy PDF files to: `data/new_books/`
   - System processes them automatically
   - Wait for "Processing complete" message

3. **Start Chatting**

   ```
   What was the main point in Chapter 3?
   Answer: Based on your documents, Chapter 3 discusses...
      Source: book1.pdf (page 45)
   
   Compare the theories from document A and B
   Answer: According to your documents...
      Source: docA.pdf (page 12)
      Source: docB.pdf (page 8)
   ```

### CLI Interface

```bash
# Start interactive chat
alp

# Process documents only
alp --ingest-only

# Start API server
alp --api

# View system health
alp --status

# Create backup
alp --backup
```

### API Interface

```bash
# Start API server
alp-api

# Or using uvicorn directly
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

**API Endpoints:**

- `POST /chat` - Ask questions
- `POST /chat/batch` - Batch chat queries (up to 10 queries in parallel)
- `GET /status` - System health
- `POST /ingest` - Process documents
- `GET /docs` - Interactive API documentation

The v2.0.0 frontend provides a modern interface for these endpoints. See Frontend Versions section below.

### Python Integration

```python
from src.chat import create_chat_engine
from src.utils import load_config, setup_logging_advanced

# Initialize
config = load_config()
logger = setup_logging_advanced(config)
engine = create_chat_engine(config, logger)

# Ask questions
result = engine.ask_question("What is machine learning?")
print(result['answer'])
```

---

## Frontend Versions

ALP provides two frontend interfaces to suit different needs:

### Version 2.0.0 (TypeScript/Vite) - RECOMMENDED

The modern frontend built with TypeScript and Vite. This version includes comprehensive testing and modern UI features.

**Location:** frontend-v2/  
**Status:** Active development (TypeScript/Vite)  
**Features:**

- 7 frontend test suites (not a full E2E coverage claim)
- Event delegation for reliable interactions
- Full file upload support (click and drag-drop)
- Working backend connection
- Modern TypeScript architecture

**Setup:**

```bash
cd frontend-v2
npm install
npm run dev
```

### Version 0.5.0 (Lit/Web Components)

The original frontend using Lit library. Stable and functional.

**Location:** src/ (root folder)  
**Status:** Legacy  
**Features:**

- Web Components architecture
- Shadow DOM encapsulation
- Legacy Lit implementation

**Setup:**

```bash
npm install
npm run dev
```

See docs/frontend/START_HERE.md for detailed frontend documentation.

---

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   CLI/Web UI    │────│  Application    │────│   Data Layer    │
│   Interface     │    │    Layer        │    │   (ChromaDB)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Rich UI       │    │ Business Logic  │    │ Vector Storage  │
│  FastAPI Web    │    │  (Chat/Ingest)  │    │ + Metadata      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Core Components

- **Chat Engine** (`src/chat.py`) - RAG-based question answering
- **Ingestion Pipeline** (`src/ingest.py`) - Document processing
- **Security Manager** (`src/security.py`) - Authentication & encryption
- **Analytics** (`src/analytics.py`) - Performance monitoring
- **CLARA Deep Context** (`src/ingest.py`, `src/chat.py`) - Deep compression and dual-collection retrieval for long-context questions
- **Utilities** (`src/utils.py`) - Configuration & helpers

---

## Configuration

### Environment Variables

```bash
# Copy template and configure
cp .env.example .env

# Edit .env with your settings
API_KEY=your-secure-api-key
EMBEDDING_DEVICE=cuda  # or cpu
LOG_LEVEL=INFO
```

### Model Selection

- **GPU Available**: Llama3-8B (fast, accurate)
- **CPU Only**: TinyLlama (slower but works anywhere)
- **Embeddings**: all-MiniLM-L6-v2 (fast, efficient)

---

## Advanced Configuration

### Performance Tuning

```yaml
# config.yaml
tuning:
  chunk_sizes_to_test: [256, 512, 1024]
  max_tokens_to_test: [256, 512, 1024]
  target_retrieval_time_seconds: 5.0
  target_generation_time_seconds: 60.0

performance:
  max_workers: 4
  use_process_pool: false
  query_cache_ttl: 300
  batch_size: 32
```

### Security Settings

```yaml
security:
  max_login_attempts: 3
  lockout_duration_seconds: 300
  backup_encryption_enabled: true
  require_authentication: true
```

### CLARA Deep Context Settings

```yaml
# config.yaml
clara:
  enabled: true              # Feature flag; set false to disable CLARA entirely
  compression_model: "microsoft/DialoGPT-medium"  # Example compression model
  deep_collection_name: "alp_deep_knowledge_base"
  compression_threshold: 4096
  max_context_length: 10000
  cpu_fallback_enabled: true
```

---

## Performance Metrics

> **Note:** The figures below are unverified historical/illustrative estimates from earlier optimization notes, not reproducible benchmark results for the current working tree.

| Metric | GPU | CPU |
|--------|-----|-----|
| Document Ingestion | 200 pages/min (async) | 40 pages/min (async) |
| Question Retrieval | <0.7 seconds (cached) | 0.8-1.5 seconds (cached) |
| Answer Generation | 5-10 seconds | 30-60 seconds |
| Memory Usage | 4-8GB | 2-4GB |

**Optimization Features:**

- Async ingestion pipeline for parallel processing
- Chunking result caching
- Query result caching (TTL: 5 minutes)
- Model warmup to avoid cold start
- Batch query processing

---

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test suites
pytest tests/unit/
pytest tests/integration/
pytest tests/e2e/
```

---

## Deployment

### Docker Production

```bash
# Build and deploy
docker-compose -f docker-compose.prod.yml up -d

# With SSL certificates
docker-compose -f docker-compose.ssl.yml up -d
```

### Cloud Deployment

- **AWS**: ECS with RDS PostgreSQL
- **GCP**: Cloud Run with Cloud SQL
- **Azure**: Container Instances with Azure Database

---

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run code formatting
black src/ tests/
ruff check src/ tests/

# Type checking
mypy src/
```

---

## Documentation

- [User Guide](docs/USER_GUIDE.md)
- [Developer Guide](docs/development/architecture.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [API Documentation](docs/interfaces/api-quickstart.md)
- [Configuration Reference](docs/configuration/config-reference.md)
- [Performance & Testing Report](docs/archive/PERFORMANCE_TESTING_REPORT.md) - Recent optimizations
- [Frontend-v2 Guide](frontend-v2/README.md) - New frontend with React/Vite

---

## Troubleshooting

### Common Issues

**"ChromaDB not found"**

```bash
# Add documents to data/new_books/
# Run: alp --ingest-only
```

**"CUDA out of memory"**

```bash
# Set to CPU mode in config.yaml
model:
  embedding_device: cpu
```

**"Permission denied"**

```bash
# Check file permissions
chmod 600 data/.password_hash
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- [ChromaDB](https://github.com/chroma-core/chroma) - Vector database
- [LangChain](https://github.com/langchain-ai/langchain) - RAG framework
- [Sentence Transformers](https://github.com/UKPLab/sentence-transformers) - Embeddings
- [Transformers](https://github.com/huggingface/transformers) - LLM models
- [FastAPI](https://github.com/tiangolo/fastapi) - Web framework
- [Rich](https://github.com/Textualize/rich) - Terminal UI

---

## Support

- [Bug Reports](https://github.com/Bobbymkr/alp_project/issues)
- [Discussions](https://github.com/Bobbymkr/alp_project/discussions)
- [Email](mailto:bobbym9189@gmail.com)

---

## Recent Updates

See docs/archive/FRONTEND_IMPROVEMENTS_SUMMARY.md for detailed information about recent bug fixes, refactoring, and testing improvements (February 2026).

---

<div align="center">

**[Star this repo if it helped you!]**

Made with care by [Bobby](https://github.com/Bobbymkr)

Last Updated: December 23, 2026

</div>
