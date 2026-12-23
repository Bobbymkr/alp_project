# ALP - Autonomous Learning Partner

<p align="center">
  <img src="https://img.shields.io/badge/ALP-Autonomous%20Learning%20Partner-blue?style=for-the-badge" alt="ALP Logo"/>
  <img src="https://img.shields.io/badge/version-4.1.0-green?style=for-the-badge" alt="Version"/>
  <img src="https://img.shields.io/badge/license-MIT-purple?style=for-the-badge" alt="License"/>
  <img src="https://img.shields.io/badge/python-3.8%2B-blue?style=for-the-badge&logo=python" alt="Python"/>
  <img src="https://img.shields.io/badge/Status-Prototype%20%2F%20In%20Development-yellow?style=for-the-badge" alt="Status: Prototype"/>
</p>

---

## Why ALP? The Problem It Explores

A **developing local-first research-assistant/RAG prototype** built to:
- ✅ Ingest and retrieve from your own PDF documents locally
- ✅ Target source-cited answers *(end-to-end citation fidelity not yet formally benchmarked)*
- ✅ Default to **local-only operation** *(optional remote modes exist; dependency/model setup traffic is outside code-level guards)*
- ✅ Run with free, self-hosted tools (e.g., Ollama / Phi-3 Mini + ChromaDB)

---

## Current Capabilities & Boundaries

| Area | ALP (current prototype) | Status / Boundary |
|------|-------------------------|-------------------|
| Privacy | Local-only by default | Optional remote modes exist; not a network-wide no-egress audit |
| Data & Cleanup | Local storage + cleanup routine | Cleanup logs errors without failing `raw_content_deleted` |
| Source Citations | Target design | Citation fidelity not yet formally benchmarked |
| Graph Lookup | Three-way routing with ChromaDB fallback | Relational graph lookup currently returns an empty list |
| Confidence Scoring | Weighted heuristic | Not empirically calibrated probabilities |

### Project Snapshot

```
• Prototype / active development (not production-hardened)
• 8,000+ lines of Python source under src/
• Docker & docker-compose files present for containerized setup
• 20 test_*.py files under tests/ (formal coverage/E2E benchmarks unvalidated)
• Experimental multi-perspective & conflict-detection components
• PDF extraction benchmarking scripts covering 7 tools
```

---

## What ALP Can Do

### 1. Document Q&A with Sources *(illustrative example)*
```
You: "What are the main risks mentioned in this report?"
ALP: "There are three main risks identified:

1. Market Volatility (Page 3)
   'The market shows high volatility in Q3...'
   
2. Supply Chain Issues (Page 7)
   'Supply chain disruptions continue to impact...'
   
3. Regulatory Changes (Page 12)
   'New compliance requirements are expected...'

[Sources: document1.pdf, annual_report.pdf]"
```

### 2. Multi-Perspective Analysis *(illustrative example — confidence is heuristic, not calibrated)*
```
You: "What are different viewpoints on AI regulation?"
ALP: Here's what I found:

PRO (Supporting AI Regulation):
• "Framework needed for accountability" - TechPolicy Weekly
• "Protects consumer rights" - Consumer Reports

CON (Against AI Regulation):
• "Stifles innovation" - Innovation First
• "Competitive disadvantage" - Tech Council

NEUTRAL:
• "Needs balanced approach" - Brookings Institute

Confidence: 87% (based on 12 sources)
```

### 3. Deep Document Understanding
- **50+ page documents** - ALP uses CLARA system for deep context
- **Multi-format support** - PDF, YouTube, audio, video
- **Automatic duplicate detection** - SHA256 hashing

---

## Real-World Use Cases

### 🏢 Enterprise
- Analyze internal documents, policies, reports
- Research competitor analysis
- Compliance document review

### 🔬 Research
- Literature review assistant
- Paper summarization
- Cross-reference finding

### 📚 Personal Learning
- Book notes & Q&A
- Course material digestion
- Note organization

### 💼 Legal/Financial
- Contract analysis
- Financial report extraction
- Regulatory document review

---

## Quick Comparison *(target design)*

| Feature | ALP (prototype) | Hosted ChatGPT | Hosted Claude |
|---------|-----------------|----------------|---------------|
| Local-only default | ✅ *(optional remote modes)* | ❌ | ❌ |
| Your Documents | ✅ | Varies | Varies |
| Source Citations | Target design *(unvalidated)* | Varies | Varies |
| Self-Hosted | ✅ | ❌ | ❌ |
| Open Source / Free | ✅ | Paid tiers | Paid tiers |

---

## Getting Started in 30 Seconds

```bash
# 1. Clone
git clone https://github.com/Bobbymkr/alp_project.git
cd alp_project

# 2. Install
pip install -e .

# 3. Run
alp

# 4. Add documents to data/new_books/
# 5. Ask questions!
```

*Requires local setup/model downloads first (e.g., Ollama / Phi-3 Mini).*

---

## Known Limitations

- Active relational graph lookup in `src/retriever/graph_retriever.py` currently returns an empty list and falls back to ChromaDB vector search.
- Perspective confidence uses configurable weighted heuristics (`src/perspective/confidence.py`), not calibrated correctness probabilities.
- Informal local PDF testing with Ollama (Phi-3 Mini) has been run, but formal accuracy, citation-fidelity, neutrality, and full test-coverage benchmarks remain unvalidated.
- Cleanup error handling in `src/learning/learning_processor.py` logs deletion exceptions without failing the `raw_content_deleted` flag.

---

## Architecture Overview

```
┌─────────────────────────────────────────┐
│           Frontend (TypeScript)          │
│         React + Vite + TypeScript       │
└──────────────────┬──────────────────────┘
                   │ REST API
┌──────────────────▼──────────────────────┐
│            API Layer (FastAPI)           │
│   Auth │ Rate Limiting │ Validation      │
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│          Core Layer (Python)             │
│  Chat Engine │ Ingestion │ Security      │
│  Perspective │ Analytics │ Learning     │
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│           Data Layer                     │
│   ChromaDB (Vectors) │ PDF Storage       │
└─────────────────────────────────────────┘
```

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React, TypeScript, Vite |
| API | FastAPI, Python 3.8+ |
| Database | ChromaDB (Vector) |
| Embeddings | sentence-transformers |
| LLM | Ollama (Llama3, etc.) |
| Security | bcrypt, cryptography |

---

## Documentation

| Document | Description |
|----------|-------------|
| [README.md](README.md) | Full documentation |
| [FEATURES.md](FEATURES.md) | Detailed features |
| [USER_GUIDE.md](docs/USER_GUIDE.md) | User manual |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | Deployment guide |

---

## Support & Contribution

- ⭐ Star us on GitHub
- 📖 Read the [docs](docs/README.md)
- 🐛 Report issues
- 🤝 Contribute

---

<p align="center">
  <strong>ALP - Local-First Research Assistant Prototype</strong><br/>
  Local-Only Default • Open Source • In Active Development
</p>
