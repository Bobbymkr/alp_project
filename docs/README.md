# ALP Documentation

**Autonomous Learning Partner (ALP)** - A private, offline AI for document learning and question answering.

---

## Quick Links

| I Want To... | Go To |
|--------------|-------|
| Get started quickly | [User Guide](USER_GUIDE.md) |
| Install ALP | [Installation Guide](getting-started/installation.md) |
| Add my documents | [Document Ingestion](workflows/ingestion.md) |
| Ask questions | [Chat Guide](workflows/chat.md) |
| Change settings | [Configuration Reference](configuration/config-reference.md) |
| Fix a problem | [Troubleshooting](troubleshooting/common-issues.md) |

---

## Getting Started

### For New Users

1. **[System Requirements](getting-started/requirements.md)** - Check if your system is compatible
2. **[Installation Guide](getting-started/installation.md)** - Install ALP step by step
3. **[First Run Setup](getting-started/first-run.md)** - Create password and verify setup
4. **[User Guide](USER_GUIDE.md)** - Learn how to use ALP

### For Developers

1. **[API Quick Start](interfaces/api-quickstart.md)** - Use the REST API
2. **[API Reference](interfaces/api-reference.md)** - All endpoints documented
3. **[API Examples](interfaces/api-examples.md)** - Code examples in Python and JavaScript

---

## User Paths

### Path 1: Beginner - First Time User

Start here if you are new to ALP:

1. [System Requirements](getting-started/requirements.md)
2. [Installation Guide](getting-started/installation.md)
3. [First Run Setup](getting-started/first-run.md)
4. [User Guide](USER_GUIDE.md)
5. [Add Documents](workflows/ingestion.md)
6. [Ask Questions](workflows/chat.md)

### Path 2: Power User - CLI Focus

For users who prefer the command line:

1. [CLI Quick Start](interfaces/cli-quickstart.md)
2. [CLI Complete Guide](interfaces/cli-guide.md)
3. [CLI Scripting](interfaces/cli-scripting.md)

### Path 3: Developer - API Integration

For integrating ALP into applications:

1. [API Quick Start](interfaces/api-quickstart.md)
2. [API Reference](interfaces/api-reference.md)
3. [API Examples](interfaces/api-examples.md)

### Path 4: DevOps - Deployment

For deploying ALP to production:

1. [Docker Quick Start](interfaces/docker-quickstart.md)
2. [Local Deployment](deployment/local.md)
3. [Server Deployment](deployment/server.md)
4. [Docker Production](deployment/docker-production.md)

---

## Documentation by Topic

### Configuration

- [Configuration Reference](configuration/config-reference.md) - All settings explained
- [Environment Variables](configuration/environment-variables.md) - .env file setup
- [Security Settings](configuration/security.md) - Authentication and access control
- [Performance Tuning](configuration/performance.md) - Optimize for your hardware
- [Vision Processing](configuration/vision-processing.md) - Process scanned PDFs

### Workflows

- [Document Ingestion](workflows/ingestion.md) - Add PDFs, YouTube, audio
- [Chat and Q&A](workflows/chat.md) - Ask questions and get answers
- [Batch Processing](workflows/batch-processing.md) - Process many documents
- [Backup and Restore](workflows/backup-restore.md) - Protect your data

### Interfaces

- [CLI Quick Start](interfaces/cli-quickstart.md) - Command line basics
- [CLI Complete Guide](interfaces/cli-guide.md) - All CLI features
- [API Quick Start](interfaces/api-quickstart.md) - REST API basics
- [API Reference](interfaces/api-reference.md) - All endpoints
- [Docker Quick Start](interfaces/docker-quickstart.md) - Container deployment

### Troubleshooting

- [Common Issues](troubleshooting/common-issues.md) - Quick fixes
- [Performance Issues](troubleshooting/performance.md) - Speed and memory

### Advanced Features

- [Multi-Perspective Chat](workflows/multi-perspective-chat.md) - Balanced analysis
- [Domain Learning](workflows/domain-learning.md) - Specialized knowledge areas

---

## What's New in Version 4.0

### Settings Management

You can now customize ALP by editing `config.yaml` directly. See [Configuration Reference](configuration/config-reference.md).

### Vision Processing

Process scanned PDFs with AI-powered vision loaders. See [Vision Processing Guide](configuration/vision-processing.md).

### Multi-Perspective Analysis

Get balanced answers with pro/con/neutral viewpoints. See [Multi-Perspective Chat](workflows/multi-perspective-chat.md).

### Domain Management

Organize documents into specialized knowledge areas. See [Domain Learning](workflows/domain-learning.md).

---

## Common Tasks

### I want to change settings

1. Open `config.yaml` in a text editor
2. Find the setting you want to change
3. Edit the value
4. Save and restart ALP

See [Configuration Reference](configuration/config-reference.md) for all settings.

### I want to process scanned PDFs

1. Enable vision in `config.yaml`:
   ```yaml
   universal_ingestion:
     vision:
       enabled: true
       primary_loader: "mineru"
   ```
2. Copy PDFs to `data/new_books/`
3. Run option 1 (Ingest New Books)

See [Vision Processing Guide](configuration/vision-processing.md) for details.

### I want to make ALP faster

Edit `config.yaml`:
```yaml
rag:
  retrieval_top_k: 3
model:
  llm_max_tokens: 256
```

See [Performance Tuning](configuration/performance.md) for more options.

### I want to use the API

1. Start the API server: `uvicorn api.app:app --host 0.0.0.0 --port 8000`
2. Access at: http://localhost:8000/docs
3. Use your API key in requests

See [API Quick Start](interfaces/api-quickstart.md) for details.

---

## Help and Support

### Before Asking for Help

1. Read the [User Guide](USER_GUIDE.md)
2. Check [Common Issues](troubleshooting/common-issues.md)
3. Look at `logs/alp.log` for errors

### When Asking for Help

Provide this information:
- What you were trying to do
- What error you saw
- Your Python version: `python --version`
- Your operating system
- Last 20 lines of `logs/alp.log`

---

## Documentation Index

### Getting Started

| Document | Description |
|----------|-------------|
| [System Requirements](getting-started/requirements.md) | Hardware and software needs |
| [Installation Guide](getting-started/installation.md) | Step-by-step installation |
| [First Run Setup](getting-started/first-run.md) | Password and initial setup |

### User Guide

| Document | Description |
|----------|-------------|
| [User Guide](USER_GUIDE.md) | Complete user manual |
| [Document Ingestion](workflows/ingestion.md) | Add documents to ALP |
| [Chat and Q&A](workflows/chat.md) | Ask questions |

### Configuration

| Document | Description |
|----------|-------------|
| [Config Reference](configuration/config-reference.md) | All settings |
| [Environment Variables](configuration/environment-variables.md) | .env setup |
| [Security Settings](configuration/security.md) | Authentication |
| [Performance Tuning](configuration/performance.md) | Optimization |
| [Vision Processing](configuration/vision-processing.md) | Scanned PDFs |

### Interfaces

| Document | Description |
|----------|-------------|
| [CLI Quick Start](interfaces/cli-quickstart.md) | Command line basics |
| [CLI Guide](interfaces/cli-guide.md) | Full CLI documentation |
| [API Quick Start](interfaces/api-quickstart.md) | REST API basics |
| [API Reference](interfaces/api-reference.md) | All endpoints |

### Troubleshooting

| Document | Description |
|----------|-------------|
| [Common Issues](troubleshooting/common-issues.md) | Quick fixes |
| [Performance Issues](troubleshooting/performance.md) | Speed problems |

### Advanced

| Document | Description |
|----------|-------------|
| [Multi-Perspective Chat](workflows/multi-perspective-chat.md) | Balanced analysis |
| [Domain Learning](workflows/domain-learning.md) | Knowledge domains |
| [Batch Processing](workflows/batch-processing.md) | Large-scale operations |

---

## License

ALP is released under the MIT License. See [LICENSE](../LICENSE).
