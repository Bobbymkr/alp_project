# ALP User Guide

**Autonomous Learning Partner (ALP)** - Your offline, privacy-first AI for document learning and question answering.

## 📚 Documentation Structure

### 🚀 Getting Started
- [System Requirements](getting-started/requirements.md) - Hardware, software, and compatibility
- [Installation Guide](getting-started/installation.md) - 4 methods: Direct, Virtual Env, Docker, Dev
- [First Run Setup](getting-started/first-run.md) - Initial configuration and authentication

### 💻 Interfaces (Choose Your Path)

**⭐ CLI (Recommended for Power Users)**
- [CLI Quick Start](interfaces/cli-quickstart.md) - Get started in 5 minutes
- [CLI Complete Guide](interfaces/cli-guide.md) - All commands and features
- [CLI Scripting](interfaces/cli-scripting.md) - Automation and batch processing

**API (For Integrations)**
- [API Quick Start](interfaces/api-quickstart.md) - REST API in 5 minutes
- [API Complete Reference](interfaces/api-reference.md) - All endpoints
- [API Client Examples](interfaces/api-examples.md) - Python, JavaScript, curl

**Web UI (For Visual Workflow)**
- [Web UI Setup](interfaces/webui-setup.md) - Frontend installation
- [Web UI Guide](interfaces/webui-guide.md) - Features and usage

**Docker (For Production)**
- [Docker Quick Start](interfaces/docker-quickstart.md) - Single command deployment
- [Docker Complete Guide](interfaces/docker-guide.md) - Full stack setup

### 📖 Workflows
- [Document Ingestion](workflows/ingestion.md) - PDFs, YouTube, audio/video
- [Chat & Q&A](workflows/chat.md) - Asking questions and understanding citations
- [Batch Processing](workflows/batch-processing.md) - Automate large-scale ingestion
- [Backup & Restore](workflows/backup-restore.md) - Protect your knowledge base

### ⚙️ Configuration
- [Configuration Reference](configuration/config-reference.md) - Complete config.yaml guide
- [Environment Variables](configuration/environment-variables.md) - .env file reference
- [Security Settings](configuration/security.md) - Authentication and access control
- [Performance Tuning](configuration/performance.md) - Optimize for your hardware

### 🔧 Troubleshooting
- [Common Issues](troubleshooting/common-issues.md) - Quick fixes for common problems
- [Performance Issues](troubleshooting/performance.md) - Speed and memory optimization
- [Error Messages](troubleshooting/errors.md) - Understanding logs and errors

### 🚀 Deployment
- [Local Deployment](deployment/local.md) - Run on your machine (⭐ Focus)
- [Server Deployment](deployment/server.md) - Deploy to private server
- [Cloud Deployment](deployment/cloud.md) - AWS, GCP, Azure guides
- [Docker Production](deployment/docker-production.md) - Production-ready containers

### 👨‍💻 Development
- [Contributing Guide](development/contributing.md) - How to contribute to ALP
- [Architecture Overview](development/architecture.md) - System design and components
- [API Development](development/api-development.md) - Extending the API
- [Frontend Development](development/frontend-development.md) - Working on the UI
- [Testing Guide](development/testing.md) - Running tests and QA

## 🎯 Quick Start

### For End Users (5 minutes)

```bash
# 1. Clone repository
git clone https://github.com/your-org/alp.git
cd alp

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run ALP
python main.py

# 4. Follow the interactive menu
# - Set your master password
# - Select "Ingest New Books" to add PDFs
# - Select "Chat with Knowledge Base" to ask questions
```

### For Developers (10 minutes)

```bash
# 1. Clone with full history
git clone https://github.com/your-org/alp.git
cd alp

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# 3. Install dev dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 4. Run tests
pytest tests/ -v

# 5. Start development server
python main.py
```

## 📊 Interface Comparison

| Interface | Best For | Setup Time | Learning Curve | Features |
|-----------|----------|------------|----------------|----------|
| **CLI** ⭐ | Power users, scripting | 2 min | Low | Full access |
| **API** | Integrations, apps | 5 min | Medium | Programmatic |
| **Web UI** | End users, visual | 10 min | Low | User-friendly |
| **Docker** | Production, teams | 5 min | Medium | Consistent |

## 🔍 Choose Your Path

### Path A: I want to use ALP (End User)
→ Start with [Installation Guide](getting-started/installation.md) → [CLI Quick Start](interfaces/cli-quickstart.md) → [Document Ingestion](workflows/ingestion.md)

### Path B: I want to integrate ALP into my app (Developer)
→ Start with [API Quick Start](interfaces/api-quickstart.md) → [API Reference](interfaces/api-reference.md) → [API Examples](interfaces/api-examples.md)

### Path C: I want to contribute to ALP (Contributor)
→ Start with [Contributing Guide](development/contributing.md) → [Architecture Overview](development/architecture.md) → [Testing Guide](development/testing.md)

### Path D: I want to deploy ALP for my team (DevOps)
→ Start with [Docker Quick Start](interfaces/docker-quickstart.md) → [Docker Production](deployment/docker-production.md) → [Server Deployment](deployment/server.md)

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/your-org/alp/issues)
- **Discussions:** [GitHub Discussions](https://github.com/your-org/alp/discussions)
- **Documentation:** You're reading it! 📚

## 🆘 Quick Help

| Problem | Solution |
|---------|----------|
| Installation fails | See [Common Issues](troubleshooting/common-issues.md#installation-fails) |
| Out of memory | See [Performance Issues](troubleshooting/performance.md#out-of-memory) |
| API won't connect | See [Common Issues](troubleshooting/common-issues.md#api-connection-refused) |
| Documents not found | See [Common Issues](troubleshooting/common-issues.md#documents-not-found) |
| Slow responses | See [Performance Tuning](configuration/performance.md) |

## 🎓 Learning Resources

- **New to RAG?** Read our [RAG Explained](workflows/rag-explained.md) guide
- **New to Docker?** Try [Docker Quick Start](interfaces/docker-quickstart.md)
- **Need API help?** Check [API Examples](interfaces/api-examples.md)
- **Optimizing performance?** See [Performance Tuning](configuration/performance.md)

## 📝 License

ALP is released under the [MIT License](../LICENSE).

---

**Next Steps:**
- 👉 [System Requirements](getting-started/requirements.md) - Check if your system is compatible
- 👉 [Installation Guide](getting-started/installation.md) - Install ALP now
- 👉 [CLI Quick Start](interfaces/cli-quickstart.md) - Start using ALP in 5 minutes
