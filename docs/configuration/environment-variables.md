# Environment Variables Reference

This document lists all environment variables for ALP.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, System Administrators
**Related Documents:** [Security](security.md), [Performance](performance.md)

---

## Table of Contents

1. [Overview](#overview)
2. [Required Variables](#required-variables)
3. [Model Variables](#model-variables)
4. [System Variables](#system-variables)
5. [Security Variables](#security-variables)
6. [Feature Variables](#feature-variables)
7. [Examples](#examples)

---

## Overview

ALP uses environment variables to configure the system. Environment variables override settings in config.yaml.

**Priority order:**
1. Environment variables (highest priority)
2. config.yaml settings
3. Default values (lowest priority)

**Setting an environment variable:**

Linux/Mac:
```bash
export ALP_API_KEY=your-key-here
```

Windows:
```bash
set ALP_API_KEY=your-key-here
```

In .env file:
```bash
ALP_API_KEY=your-key-here
```

---

## Required Variables

These variables must be set for production use.

### ALP_API_KEY

**Purpose:** API key for authentication.

**Type:** String
**Format:** sk-alp-{random-string}
**Length:** At least 32 characters

**Example:**
```bash
export ALP_API_KEY=sk-alp-U91Fidz0dZ1UPYC2AYirXJ2QFUOhPWNlxR9LUBltkkQ
```

**How to generate:**
```bash
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
```

**Default:** Not set (development mode)

**Required for:**
- API server (start_api.py)
- Remote access
- Production deployment

---

### ALP_SECRET_KEY

**Purpose:** Secret key for encryption and signing.

**Type:** String
**Format:** Hexadecimal or URL-safe string
**Length:** At least 32 characters

**Example:**
```bash
export ALP_SECRET_KEY=your-secret-key-here
```

**How to generate:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**Default:** Auto-generated on first run

**Used for:**
- Backup encryption
- Session tokens
- Password hashing salt

**Warning:** Keep this secret. If lost, encrypted backups cannot be restored.

---

## Model Variables

These variables control AI models.

### ALP_MODEL_PATH

**Purpose:** Path to local LLM model files.

**Type:** String (path)
**Example:**
```bash
export ALP_MODEL_PATH=/home/user/models/llama3
```

**Default:** None (downloads from HuggingFace)

**Used by:** src/chat.py

---

### ALP_LLM_MODEL

**Purpose:** Name of the LLM model.

**Type:** String
**Example:**
```bash
export ALP_LLM_MODEL=meta-llama/Meta-Llama-3-8B-Instruct
```

**Default:** meta-llama/Meta-Llama-3-8B-Instruct

**Common models:**
- meta-llama/Meta-Llama-3-8B-Instruct
- TinyLlama/TinyLlama-1.1B-Chat-v1.0
- mistralai/Mistral-7B-Instruct-v0.2

---

### ALP_EMBEDDING_DEVICE

**Purpose:** Device for embedding generation.

**Type:** String
**Values:** cpu, cuda, mps
**Example:**
```bash
export ALP_EMBEDDING_DEVICE=cuda
```

**Default:** cpu

| Value | Meaning |
|-------|---------|
| cpu | Use CPU (works everywhere, slow) |
| cuda | Use NVIDIA GPU (fast) |
| mps | Use Apple Silicon GPU (Mac M1/M2/M3) |

---

### ALP_EMBEDDING_MODEL

**Purpose:** Name of the embedding model.

**Type:** String
**Example:**
```bash
export ALP_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

**Default:** sentence-transformers/all-MiniLM-L6-v2

**Common models:**
- sentence-transformers/all-MiniLM-L6-v2 (fast, 384 dims)
- sentence-transformers/all-mpnet-base-v2 (slower, 768 dims)
- BAAI/bge-small-en-v1.5 (good quality)

---

### ALP_LLM_TEMPERATURE

**Purpose:** LLM response randomness.

**Type:** Float
**Range:** 0.0 to 1.0
**Example:**
```bash
export ALP_LLM_TEMPERATURE=0.1
```

**Default:** 0.1

| Value | Effect |
|-------|--------|
| 0.0 | Deterministic (same output every time) |
| 0.1 | Mostly consistent (recommended) |
| 0.5 | Some variation |
| 0.7 | Creative |
| 1.0 | Very random |

---

### ALP_MAX_TOKENS

**Purpose:** Maximum tokens in LLM response.

**Type:** Integer
**Range:** 1 to 8192
**Example:**
```bash
export ALP_MAX_TOKENS=512
```

**Default:** 512

**Effect:** Limits how long the answer can be.

---

## System Variables

These variables control system behavior.

### ALP_DATA_PATH

**Purpose:** Path to data directory.

**Type:** String (path)
**Example:**
```bash
export ALP_DATA_PATH=/home/user/alp/data
```

**Default:** ./data

**Contains:**
- chroma_db/ (vector database)
- new_books/ (input PDFs)
- backups/ (database backups)
- logs/ (log files)

---

### ALP_CONFIG_PATH

**Purpose:** Path to config file.

**Type:** String (path)
**Example:**
```bash
export ALP_CONFIG_PATH=/etc/alp/config.yaml
```

**Default:** ./config.yaml

---

### ALP_LOG_LEVEL

**Purpose:** Logging verbosity.

**Type:** String
**Values:** DEBUG, INFO, WARNING, ERROR, CRITICAL
**Example:**
```bash
export ALP_LOG_LEVEL=DEBUG
```

**Default:** INFO

| Level | Use Case |
|-------|----------|
| DEBUG | Development, troubleshooting |
| INFO | Normal operation |
| WARNING | Issues that need attention |
| ERROR | Problems that affect function |
| CRITICAL | Severe errors |

---

### ALP_LOG_PATH

**Purpose:** Path to log file.

**Type:** String (path)
**Example:**
```bash
export ALP_LOG_PATH=/var/log/alp/alp.log
```

**Default:** ./logs/alp.log

---

### ALP_WORKERS

**Purpose:** Number of worker processes.

**Type:** Integer
**Example:**
```bash
export ALP_WORKERS=4
```

**Default:** Number of CPU cores

**Used for:**
- Parallel document processing
- Batch operations

---

## Security Variables

These variables control security settings.

### ALP_REQUIRE_AUTH

**Purpose:** Require authentication for API.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_REQUIRE_AUTH=true
```

**Default:** true

**When false:** API accepts all requests (development only)

---

### ALP_MAX_LOGIN_ATTEMPTS

**Purpose:** Maximum failed login attempts.

**Type:** Integer
**Example:**
```bash
export ALP_MAX_LOGIN_ATTEMPTS=3
```

**Default:** 3

**Effect:** After this many failures, account is locked.

---

### ALP_LOCKOUT_DURATION

**Purpose:** Lockout duration in seconds.

**Type:** Integer
**Example:**
```bash
export ALP_LOCKOUT_DURATION=300
```

**Default:** 300 (5 minutes)

---

### ALP_PASSWORD_MIN_LENGTH

**Purpose:** Minimum password length.

**Type:** Integer
**Example:**
```bash
export ALP_PASSWORD_MIN_LENGTH=12
```

**Default:** 8

---

### ALP_BACKUP_ENCRYPTION

**Purpose:** Enable backup encryption.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_BACKUP_ENCRYPTION=true
```

**Default:** true

---

## Feature Variables

These variables control optional features.

### ALP_CLARA_ENABLED

**Purpose:** Enable CLARA deep context.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_CLARA_ENABLED=true
```

**Default:** true

**Related:** See docs/development/clara-system.md

---

### ALP_VISION_ENABLED

**Purpose:** Enable vision-based PDF processing.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_VISION_ENABLED=true
```

**Default:** true

---

### ALP_AUDIO_ENABLED

**Purpose:** Enable audio/video transcription.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_AUDIO_ENABLED=true
```

**Default:** true

---

### ALP_UNIVERSAL_INGESTION

**Purpose:** Enable universal ingestion.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_UNIVERSAL_INGESTION=true
```

**Default:** true

---

### ALP_AUTO_PILOT

**Purpose:** Enable auto-pilot verification.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_AUTO_PILOT=true
```

**Default:** true

---

### ALP_PAGEINDEX_ENABLED

**Purpose:** Enable hierarchical retrieval.

**Type:** Boolean
**Values:** true, false
**Example:**
```bash
export ALP_PAGEINDEX_ENABLED=true
```

**Default:** true

---

## Examples

### Development Setup

```bash
# Core settings
export ALP_DATA_PATH=./data
export ALP_CONFIG_PATH=./config.yaml
export ALP_LOG_LEVEL=DEBUG

# Model settings (use CPU for development)
export ALP_EMBEDDING_DEVICE=cpu
export ALP_LLM_MODEL=TinyLlama/TinyLlama-1.1B-Chat-v1.0

# Security (relaxed for development)
export ALP_REQUIRE_AUTH=false
export ALP_BACKUP_ENCRYPTION=false

# Features
export ALP_CLARA_ENABLED=false
```

### Production Setup

```bash
# Core settings
export ALP_DATA_PATH=/opt/alp/data
export ALP_CONFIG_PATH=/etc/alp/config.yaml
export ALP_LOG_LEVEL=INFO
export ALP_LOG_PATH=/var/log/alp/alp.log

# Model settings
export ALP_EMBEDDING_DEVICE=cuda
export ALP_LLM_MODEL=meta-llama/Meta-Llama-3-8B-Instruct

# Security (strict)
export ALP_API_KEY=sk-alp-your-secure-key
export ALP_SECRET_KEY=your-32-char-secret-key
export ALP_REQUIRE_AUTH=true
export ALP_MAX_LOGIN_ATTEMPTS=3
export ALP_LOCKOUT_DURATION=300
export ALP_PASSWORD_MIN_LENGTH=12
export ALP_BACKUP_ENCRYPTION=true

# Features
export ALP_CLARA_ENABLED=true
export ALP_VISION_ENABLED=true
export ALP_AUDIO_ENABLED=true
export ALP_AUTO_PILOT=true
```

### GPU Setup (NVIDIA)

```bash
# GPU settings
export ALP_EMBEDDING_DEVICE=cuda
export ALP_LLM_MODEL=meta-llama/Meta-Llama-3-8B-Instruct

# CUDA settings (optional)
export CUDA_VISIBLE_DEVICES=0
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
```

### Mac Setup (Apple Silicon)

```bash
# GPU settings
export ALP_EMBEDDING_DEVICE=mps

# Model settings (smaller for Mac)
export ALP_LLM_MODEL=TinyLlama/TinyLlama-1.1B-Chat-v1.0
```

---

## Related Documents

- [Security Configuration](security.md) - Security settings
- [Performance Tuning](performance.md) - Performance settings
- [Backend Architecture](architecture.md) - System overview
- [Configuration Reference](README.md) - Config file reference
