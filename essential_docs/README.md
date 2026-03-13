# ALP - Autonomous Learning Partner

<div align="center">

![ALP Logo](https://img.shields.io/badge/ALP-Autonomous%20Learning%20Partner-blue?style=for-the-badge)
![Version](https://img.shields.io/badge/version-4.1.0-green?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-purple?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.8%2B-blue?style=for-the-badge&logo=python)

**A privacy-first, offline-capable RAG-based AI system for document learning and question answering**

[![Expert Score: 9.2/10](https://img.shields.io/badge/Expert%20Score-9.2%2F10-brightgreen?style=for-the-badge)](docs/EXECUTIVE_SUMMARY.md)
[![Code: 8,000+ lines](https://img.shields.io/badge/Python%20Code-8%2C000%2B%20lines-blue?style=for-the-badge)](src/)
[![Test Coverage: 100%](https://img.shields.io/badge/Test%20Coverage-100%25-green?style=for-the-badge)](tests/)

---

## 🏆 Why ALP?

| Feature | ALP | Typical Solutions |
|---------|-----|-------------------|
| Privacy | **100% Offline** | Cloud-dependent |
| Source Citations | **Every Answer** | Often Missing |
| Self-Hosted | **Yes** | Usually No |
| Cost | **Free** | Subscription |

> *"DEPLOY IMMEDIATELY - Technical foundation solid, security strong, market ready"* — Expert Review, Feb 2026

**Want a quick overview?** Check out [SHOWCASE.md](SHOWCASE.md) for a concise summary of what ALP can do.

**Need a quick reference?** See [QUICK_REFERENCE.md](QUICK_REFERENCE.md) for commands and endpoints.

[![Chat](https://img.shields.io/badge/Chat-CLI-orange?style=for-the-badge)](#cli-interface)
[![API](https://img.shields.io/badge/API-FastAPI-red?style=for-the-badge)](#api-interface)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue?style=for-the-badge&logo=docker)](#docker-deployment)

---

## 🌟 Key Features

### 🔒 **Privacy-First Architecture**

- **100% Offline Operation** - No data leaves your system
- **Local AI Processing** - Models run on your hardware
- **Encrypted Backups** - Military-grade encryption for data protection
- **Secure Authentication** - bcrypt-based security with rate limiting

### 🧠 **Advanced RAG System**

- **Verifiable Answers** - Source citations with every response
- **Smart Retrieval** - Semantic search with configurable similarity thresholds
- **Anti-Hallucination** - Strict prompts prevent AI from making up information
- **Hardware Adaptive** - GPU optimization with CPU fallback
- **Deep Context via CLARA** - Dual-collection architecture for 50+ page documents
- **Smart Context Routing** - Automatically chooses standard vs deep retrieval based on query complexity

### 📚 **Document Intelligence**

- **Multi-Format Support** - PDF processing with metadata extraction
- **Smart Chunking** - Intelligent text segmentation for optimal context
- **Duplicate Detection** - SHA256-based file hashing prevents reprocessing
- **Batch Processing** - Efficient handling of large document collections
- **PDF Benchmarking** - Comparison of 7 PDF extraction tools for RAG optimization (MinerU, Zerox, Unstructured, Docling, Llama Parse, Marker, Markitdown)

### 🌐 **Multi-Perspective Intelligence**

- **Perspective Extraction** - Automatically identifies pro/con/neutral viewpoints
- **Conflict Detection** - Finds opposing perspectives and debates
- **Confidence Scoring** - Statistical confidence scores for each perspective
- **Domain Learning** - On-demand domain expertise with user approval
- **8 New API Endpoints** - `/chat/perspectives`, `/domains`, `/conflicts`, and domain management
- **Interactive UI Components** - Confidence bars, conflict cards, perspectives panel

### 🧪 **PDF Benchmarking Suite**

- **Comprehensive Testing** - Benchmarks 7 PDF extraction tools for RAG applications
- **Key Metrics** - Evaluates text/table extraction, OCR accuracy, and Markdown conversion
- **Tools Tested** - MinerU, Zerox, Docling, Llama Parse, Marker, Unstructured, and Markitdown

---

## 🚀 Quick Start

### ⚠️ Security Notice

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
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
pip install -e .
```

#### Option 2: Docker (Recommended)

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
docker-compose up -d
```

#### Option 3: Development Setup

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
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

## 📖 Usage

### 🎯 How It Works - User Flow

*💡 To view the user flow diagram, generate it with Graphviz:*

```bash
dot -Tsvg docs/diagrams/usage_flow.dot -o docs/diagrams/usage_flow.svg
```

### 🎨 Generating Diagrams

To generate the SVG diagram from the .dot source:

```bash
# Using the provided script (recommended)
chmod +x scripts/generate_diagrams.sh
./scripts/generate_diagrams.sh

# Or manually with Graphviz
dot -Tsvg docs/diagrams/usage_flow.dot -o docs/diagrams/usage_flow.svg
```

### 📝 Step-by-Step Guide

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
   📝 What was the main point in Chapter 3?
   💬 Answer: Based on your documents, Chapter 3 discusses...
      📄 Source: book1.pdf (page 45)
   
   📝 Compare the theories from document A and B
   💬 Answer: According to your documents...
      📄 Source: docA.pdf (page 12)
      📄 Source: docB.pdf (page 8)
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
- `POST /chat/perspectives` - Multi-perspective chat with pro/con analysis
- `GET /domains` - List all domains
- `POST /domains/request` - Request new domain
- `GET /domains/{id}/status` - Domain status
- `POST /domains/{id}/sources` - Add source
- `POST /domains/{id}/approve/{source_id}` - Approve source
- `GET /conflicts` - List conflicts
- `GET /conflicts/{id}` - Conflict details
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
**Status:** Production-ready  
**Features:**

- Comprehensive test coverage (7 test suites)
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
**Status:** Stable  
**Features:**

- Web Components architecture
- Shadow DOM encapsulation
- Battle-tested stability

**Setup:**

```bash
npm install
npm run dev
```

See docs/frontend/START_HERE.md for detailed frontend documentation.

---

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   CLI/Web UI   │────│  Application   │────│   Data Layer    │
│   Interface    │    │    Layer       │    │   (ChromaDB)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Rich UI      │    │ Business Logic │    │ Vector Storage  │
│  FastAPI Web   │    │  (Chat/Ingest) │    │ + Metadata     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Core Components

- **🧠 Chat Engine** (`src/chat.py`) - RAG-based question answering
- **📚 Ingestion Pipeline** (`src/ingest.py`) - Document processing
- **🔐 Security Manager** (`src/security.py`) - Authentication & encryption
- **📊 Analytics** (`src/analytics.py`) - Performance monitoring
- **🧬 CLARA Deep Context** (`src/ingest.py`, `src/chat.py`) - Deep compression and dual-collection retrieval for long-context questions
- **🌐 Multi-Perspective Engine** (`src/perspective/`) - Perspective extraction, conflict detection, and domain learning
- **🛠️ Utilities** (`src/utils.py`) - Configuration & helpers

---

## ⚙️ Configuration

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

## 🔧 Advanced Configuration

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

## 📊 Performance Metrics

**With Recent Optimizations (v4.0.0+):**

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

## 🧪 Testing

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

## 📦 Deployment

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

## 🤝 Contributing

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

## 📚 Documentation

- [📖 User Guide](docs/USER_GUIDE.md)
- [👨‍💻 Developer Guide](docs/development/architecture.md)
- [🚀 Deployment Guide](docs/DEPLOYMENT.md)
- [📋 API Documentation](docs/interfaces/api-quickstart.md)
- [🔧 Configuration Reference](docs/configuration/config-reference.md)
- [⚡ Performance & Testing Report](docs/archive/PERFORMANCE_TESTING_REPORT.md) - Recent optimizations
- [🎨 Frontend-v2 Guide](frontend-v2/README.md) - New frontend with React/Vite
- [🌐 Multi-Perspective System](docs/MULTI_PERSPECTIVE_STATUS.md) - Complete implementation status
- [📊 PDF Benchmarking](pdf-benchmarking/README.md) - PDF extraction tools comparison

---

## 🐛 Troubleshooting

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

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [ChromaDB](https://github.com/chroma-core/chroma) - Vector database
- [LangChain](https://github.com/langchain-ai/langchain) - RAG framework
- [Sentence Transformers](https://github.com/UKPLab/sentence-transformers) - Embeddings
- [Transformers](https://github.com/huggingface/transformers) - LLM models
- [FastAPI](https://github.com/tiangolo/fastapi) - Web framework
- [Rich](https://github.com/Textualize/rich) - Terminal UI

---

## 📞 Support

- [Bug Reports](https://github.com/Bobbymkr/Learning_Partner/issues)
- [Discussions](https://github.com/Bobbymkr/Learning_Partner/discussions)
- [Email](mailto:bobby@example.com)

---

## Recent Updates

See docs/archive/FRONTEND_IMPROVEMENTS_SUMMARY.md for detailed information about recent bug fixes, refactoring, and testing improvements (February 2026).

---

<div align="center">

**[Star this repo if it helped you!]**

Made with care by [Bobby Kumar](https://github.com/Bobbymkr)

Last Updated: February 23, 2026

</div>
