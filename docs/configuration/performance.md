# Performance Tuning Guide

This document explains how to optimize ALP performance.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, System Administrators
**Related Documents:** [Configuration](environment-variables.md), [Security](security.md)

---

## Table of Contents

1. [Overview](#overview)
2. [Hardware Considerations](#hardware-considerations)
3. [Model Selection](#model-selection)
4. [Chunk Size Tuning](#chunk-size-tuning)
5. [Batch Settings](#batch-settings)
6. [Memory Management](#memory-management)
7. [Monitoring Performance](#monitoring-performance)

---

## Overview

ALP performance depends on several factors:

- Hardware (CPU, GPU, RAM)
- Model choice
- Configuration settings
- Document characteristics
- System load

This guide explains how to tune each factor.

---

## Hardware Considerations

### CPU vs GPU

ALP can use CPU or GPU for embeddings.

**CPU:**
- Works on any machine
- Slower than GPU
- Good for development
- Limited by single-thread performance

**GPU:**
- Much faster for embeddings
- Requires NVIDIA GPU with CUDA
- Needs more power
- Better for production

**Enabling GPU:**

```yaml
model:
  embedding_device: cuda
```

```bash
export ALP_EMBEDDING_DEVICE=cuda
```

### RAM Requirements

Minimum RAM: 4 GB
Recommended RAM: 16 GB

| Use Case | RAM Needed |
|----------|------------|
| Small documents (< 100 pages) | 4 GB |
| Medium documents (100-500 pages) | 8 GB |
| Large documents (> 500 pages) | 16 GB |
| Multiple large documents | 32 GB |

### Storage Speed

Storage affects:
- Document loading
- Database access
- Backup operations

**Recommended:**
- SSD (solid state drive)
- Read speed: 500+ MB/s
- Write speed: 500+ MB/s

**Configuration:**

```yaml
paths:
  data_dir: /fast/ssd/alp/data
```

---

## Model Selection

### LLM Models

The LLM generates answers.

| Model | Size | Speed | Quality |
|-------|------|-------|---------|
| TinyLlama-1.1B | 2 GB | Fast | Good |
| Llama3-8B | 16 GB | Medium | Very Good |
| Mistral-7B | 14 GB | Medium | Very Good |
| Llama3-70B | 140 GB | Slow | Excellent |

**Configuration:**

```yaml
model:
  llm_model_name: TinyLlama/TinyLlama-1.1B-Chat-v1.0
```

**Recommendation:**
- Development: TinyLlama
- Production: Llama3-8B
- High quality: Mistral-7B or Llama3-70B

### Embedding Models

Embeddings convert text to vectors.

| Model | Dimensions | Speed | Quality |
|-------|------------|-------|---------|
| all-MiniLM-L6-v2 | 384 | Fast | Good |
| all-mpnet-base-v2 | 768 | Medium | Better |
| bge-small-en-v1.5 | 512 | Fast | Good |

**Configuration:**

```yaml
model:
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2
```

**Recommendation:**
- Default: all-MiniLM-L6-v2
- Higher quality: all-mpnet-base-v2

---

## Chunk Size Tuning

Chunk size affects retrieval quality and speed.

### Understanding Chunk Size

| Chunk Size | Pros | Cons |
|------------|------|------|
| Small (256) | Fast retrieval, precise | May miss context |
| Medium (500) | Balanced | Default choice |
| Large (1000) | More context | Slower, may include noise |

### Recommended Settings

**For simple questions:**
```yaml
text_processing:
  chunk_size: 256
  chunk_overlap: 25
```

**For complex questions:**
```yaml
text_processing:
  chunk_size: 1000
  chunk_overlap: 100
```

**Default (balanced):**
```yaml
text_processing:
  chunk_size: 500
  chunk_overlap: 50
```

### Testing Different Sizes

Use the tuning feature:

```yaml
tuning:
  chunk_sizes_to_test:
    - 256
    - 512
    - 1024
  test_query: "What is this document about?"
```

Run tuning:

```bash
python -m src.tuning
```

---

## Batch Settings

### Performance Configuration

```yaml
performance:
  batch_size: 32
  max_workers: 4
  timeout_seconds: 300
```

| Setting | Description | Recommended |
|---------|-------------|-------------|
| batch_size | Documents per batch | CPU cores |
| max_workers | Parallel workers | CPU cores |
| timeout_seconds | Max processing time | 300 |

### Adjusting for Hardware

**Low-end machine (2 cores):**
```yaml
performance:
  batch_size: 2
  max_workers: 2
  timeout_seconds: 600
```

**High-end machine (8+ cores):**
```yaml
performance:
  batch_size: 32
  max_workers: 8
  timeout_seconds: 300
```

### Async Settings

For API server:

```yaml
api:
  workers: 4
  timeout_keep_alive: 5
```

---

## Memory Management

### Reducing Memory Usage

**Option 1: Use CPU for embeddings**

```yaml
model:
  embedding_device: cpu
```

**Option 2: Smaller model**

```yaml
model:
  llm_model_name: TinyLlama/TinyLlama-1.1B-Chat-v1.0
```

**Option 3: Smaller batches**

```yaml
performance:
  batch_size: 8
```

**Option 4: Clear cache**

```python
import torch

# Clear GPU memory
torch.cuda.empty_cache()

# Clear model cache
torch.cuda.reset_peak_memory_stats()
```

### Monitoring Memory

```python
import psutil

# Check system memory
memory = psutil.virtual_memory()
print(f"Used: {memory.used / 1024 / 1024:.0f} MB")
print(f"Available: {memory.available / 1024 / 1024:.0f} MB")
```

```python
import torch

# Check GPU memory
if torch.cuda.is_available():
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024 / 1024 / 1024:.1f} GB")
    print(f"Used: {torch.cuda.memory_allocated() / 1024 / 1024 / 1024:.1f} GB")
```

---

## Monitoring Performance

### Using Dashboard

Run the dashboard:

```bash
python main.py
# Select option 5: Show Dashboard
```

The dashboard shows:
- System memory usage
- CPU usage
- Database size
- Document count
- Retrieval speed
- Generation speed

### Using API

Get system status:

```bash
curl http://localhost:8000/status
```

Response:

```json
{
  "status": "online",
  "model": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
  "device": "cuda",
  "document_count": 150,
  "retrieval_speed": "0.05s",
  "generation_speed": "1.2s"
}
```

### Using Logs

Check performance logs:

```bash
tail -100 logs/alp.log | grep -E "(PERFORMANCE|SPEED|TIME)"
```

Example output:

```
2025-02-12 14:30:00 - PERFORMANCE - retrieval_time: 0.05s
2025-02-12 14:30:00 - PERFORMANCE - generation_time: 1.2s
2025-02-12 14:30:00 - PERFORMANCE - total_time: 1.25s
```

### Performance Targets

| Metric | Good | Acceptable | Poor |
|--------|------|------------|------|
| Retrieval | < 0.1s | 0.1-0.5s | > 0.5s |
| Generation | < 2s | 2-10s | > 10s |
| Total | < 5s | 5-15s | > 15s |
| Memory Usage | < 50% | 50-80% | > 80% |

---

## Related Documents

- [Environment Variables](environment-variables.md) - All environment variables
- [Security](security.md) - Security settings
- [Backend Architecture](architecture.md) - System overview
