# CLARA Deep Context System

This document explains the CLARA feature for deep context retrieval in ALP.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, Power Users
**Related Documents:** [Architecture](architecture.md), [RAG Pipeline](rag-pipeline.md)

---

## Table of Contents

1. [What is CLARA](#what-is-clara)
2. [Dual-Collection Architecture](#dual-collection-architecture)
3. [Memory Token Compression](#memory-token-compression)
4. [When to Use Standard vs Deep](#when-to-use-standard-vs-deep)
5. [Auto-Switch Feature](#auto-switch-feature)
6. [Configuration](#configuration)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting](#troubleshooting)

---

## What is CLARA

CLARA stands for Comprehensive Learning and Retrieval Architecture. It is a system for deep context retrieval.

CLARA solves a common problem in RAG systems. Standard RAG splits documents into small chunks. This loses important context. CLARA preserves more context by using compressed memory tokens.

### The Problem CLARA Solves

Standard RAG works like this:

```
Document (50 pages)
      |
      v
[Split into 500 chunks]
      |
      v
[Store in database]
```

When a user asks a complex question, the system retrieves 5 chunks. But the answer might require information from page 1 and page 45. The chunks on those pages were split apart.

CLARA fixes this:

```
Document (50 pages)
      |
      v
[Split into chunks]
      |
      v
[Create memory tokens]  <- NEW STEP
      |
      v
[Store chunks + tokens]
```

A memory token is a compressed summary. It links related chunks together.

### Key Features

1. **Dual collections**: Two databases store data differently
2. **Memory compression**: Summaries link chunks together
3. **Auto-switch**: Automatically uses deep mode when needed
4. **Hybrid mode**: Uses both collections for best results

---

## Dual-Collection Architecture

CLARA uses two ChromaDB collections.

### Collection 1: Standard Collection

Name: alp_knowledge_base

Purpose: Fast retrieval for simple questions

Structure:
```
alp_knowledge_base
  |
  |-- Chunk 1 (500 chars)
  |-- Chunk 2 (500 chars)
  |-- Chunk 3 (500 chars)
  |-- ...
```

Best for:
- Single-document questions
- Quick factual lookups
- When response speed matters

### Collection 2: Deep Collection

Name: alp_deep_knowledge_base

Purpose: Deep context retrieval for complex questions

Structure:
```
alp_deep_knowledge_base
  |
  |-- Memory Token 1 (summary of pages 1-5)
  |     |-- Links to Chunk 1, Chunk 2, ..., Chunk 10
  |
  |-- Memory Token 2 (summary of pages 6-10)
  |     |-- Links to Chunk 11, Chunk 12, ..., Chunk 20
  |
  |-- ...
```

The deep collection stores:
- Memory tokens (compressed summaries)
- Original chunks (same as standard collection)
- Cross-references (links between tokens and chunks)

### How They Work Together

**Standard mode:**
1. User asks a question
2. System searches standard collection
3. Returns 5 most similar chunks

**Deep mode:**
1. User asks a question
2. System searches deep collection first
3. Finds relevant memory tokens
4. Retrieves all linked chunks
5. Returns comprehensive context

---

## Memory Token Compression

Memory tokens are summaries created from multiple chunks.

### How Memory Tokens Work

1. **Grouping**: Chunks are grouped by section or topic
2. **Compression**: Each group is summarized
3. **Storage**: Summaries are stored as memory tokens

### Compression Process

```python
from src.clara import MemoryCompressor

compressor = MemoryCompressor(config, logger)

# Group chunks by section
groups = group_chunks_by_section(all_chunks)

# Create memory token for each group
for group in groups:
    # Summarize the group
    summary = compressor.compress(group)

    # Store as memory token
    token = {
        "summary": summary,
        "source_chunks": group.chunk_ids,
        "page_range": f"{group.start_page}-{group.end_page}",
        "topic": group.main_topic
    }

    deep_collection.add(token)
```

### Compression Settings

```yaml
clara:
  compression_model: microsoft/DialoGPT-medium
  compression_quality: 0.85
  batch_compression_size: 8
  memory_token_size: 256
```

| Setting | Description |
|---------|-------------|
| compression_model | Model used for summarization |
| compression_quality | Quality vs size trade-off |
| batch_compression_size | Chunks processed at once |
| memory_token_size | Target token count |

### Token Contents

Each memory token contains:

```python
token = {
    "summary": "This section covers neural networks...",
    "keywords": ["neural network", "neurons", "weights"],
    "source_chunks": ["chunk_1", "chunk_2", ...],
    "page_range": "10-15",
    "topic": "Neural Networks",
    "relevance_score": 0.92
}
```

---

## When to Use Standard vs Deep

### Use Standard Collection When

- Question has a simple answer
- Information is in one place
- Response speed is critical
- Single document is involved

**Example questions:**
- What is the capital of France?
- When was the company founded?
- Who is the main character?

### Use Deep Collection When

- Question requires multiple pieces of information
- Information is spread across the document
- Complex reasoning is needed
- Multiple documents are involved

**Example questions:**
- How did the main character's journey change from beginning to end?
- Compare the economic policies of the first and second presidents.
- What are all the references to democracy in this document?

### Auto-Switch Feature

CLARA can automatically decide which mode to use.

```yaml
clara:
  enabled: true
  auto_switch_threshold: 8192
  use_hybrid_mode: true
```

**How auto-switch works:**

1. User submits question
2. System estimates complexity
3. If complexity > threshold, use deep mode
4. If complexity < threshold, use standard mode

**Complexity indicators:**
- Question length (longer = more complex)
- Number of question marks
- Words like "compare", "analyze", "explain"
- Number of unique topics needed

### Hybrid Mode

When hybrid mode is enabled:

```yaml
clara:
  use_hybrid_mode: true
```

1. System searches both collections
2. Combines results from both
3. Ranks by relevance
4. Returns best results

Benefits:
- No missed information
- Good for uncertain questions
- Automatic optimization

Drawbacks:
- Slightly slower
- May return more results

---

## Auto-Switch Feature

The auto-switch feature automatically selects the best retrieval mode.

### How It Works

```python
def estimate_complexity(question):
    score = 0

    # Length factor
    if len(question) > 100:
        score += 2
    elif len(question) > 50:
        score += 1

    # Complexity words
    complex_words = [
        "compare", "analyze", "explain", "describe",
        "discuss", "evaluate", "synthesize", "relationship"
    ]
    for word in complex_words:
        if word in question.lower():
            score += 1

    # Multiple questions
    question_marks = question.count('?')
    if question_marks > 1:
        score += question_marks - 1

    return score

def auto_switch(question):
    threshold = config.get("auto_switch_threshold", 8192)

    complexity = estimate_complexity(question)

    if complexity > 3:
        return "deep"
    else:
        return "standard"
```

### Configuration

```yaml
clara:
  enabled: true
  auto_switch_threshold: 8192
  use_hybrid_mode: true
```

| Parameter | Description | Default |
|-----------|-------------|---------|
| enabled | Enable CLARA | true |
| auto_switch_threshold | Token count threshold | 8192 |
| use_hybrid_mode | Use both collections | true |

### Threshold Guidelines

| Threshold | Use Case |
|-----------|----------|
| 4096 | Strict. Only very complex questions use deep mode. |
| 8192 | Balanced. Good for most use cases. |
| 16384 | Loose. More questions use deep mode. |

---

## Configuration

### Complete CLARA Configuration

```yaml
clara:
  enabled: true
  compression_model: microsoft/DialoGPT-medium
  deep_collection_name: alp_deep_knowledge_base
  compression_threshold: 4096
  max_context_length: 10000
  cpu_fallback_enabled: true
  memory_token_size: 256
  batch_compression_size: 8
  compression_quality: 0.85
  auto_switch_threshold: 8192
  use_hybrid_mode: true
```

### Parameter Descriptions

| Parameter | Type | Description |
|-----------|------|-------------|
| enabled | boolean | Enable or disable CLARA |
| compression_model | string | Model for creating memory tokens |
| deep_collection_name | string | ChromaDB collection for deep storage |
| compression_threshold | int | Min tokens to trigger compression |
| max_context_length | int | Max context for LLM input |
| cpu_fallback_enabled | boolean | Use CPU if GPU unavailable |
| memory_token_size | int | Target size for memory tokens |
| batch_compression_size | int | Chunks per compression batch |
| compression_quality | float | Quality setting (0-1) |
| auto_switch_threshold | int | Auto-switch token threshold |
| use_hybrid_mode | boolean | Use both collections |

### Disabling CLARA

To disable CLARA:

```yaml
clara:
  enabled: false
```

Or via environment variable:

```bash
export ALP_CLARA_ENABLED=false
```

---

## Performance Considerations

### Speed Comparison

| Mode | Retrieval Time | Context Size |
|------|----------------|--------------|
| Standard | Fast (0.1-0.5s) | Limited |
| Deep | Slow (1-3s) | Larger |
| Hybrid | Medium (0.5-1s) | Largest |

### Memory Usage

| Mode | RAM Usage | GPU Memory |
|------|-----------|------------|
| Standard | Low | Low |
| Deep | Medium | Medium |
| Hybrid | High | Medium |

### When to Use GPU

Use GPU for CLARA when:
- Processing many documents
- Auto-switch is enabled
- Hybrid mode is used
- Large document collections

Enable GPU:

```yaml
clara:
  compression_model: microsoft/DialoGPT-medium
```

Set device:

```yaml
model:
  embedding_device: cuda
```

---

## Troubleshooting

### Issue: CLARA Not Working

**Problem:** CLARA features are not available.

**Solutions:**

1. Check if enabled:
```yaml
clara:
  enabled: true
```

2. Check collections exist:
```python
from src.clara import CLARAEngine

engine = CLARAEngine(config, logger)
print(engine.collections_exist())
```

3. Check logs:
```bash
tail -f logs/alp.log | grep CLARA
```

### Issue: Slow Performance with CLARA

**Problem:** Queries are slow when CLARA is enabled.

**Solutions:**

1. Disable hybrid mode:
```yaml
clara:
  use_hybrid_mode: false
```

2. Increase auto-switch threshold:
```yaml
clara:
  auto_switch_threshold: 16384
```

3. Use CPU fallback:
```yaml
clara:
  cpu_fallback_enabled: true
```

4. Reduce compression quality:
```yaml
clara:
  compression_quality: 0.7
```

### Issue: Memory Errors

**Problem:** System runs out of memory.

**Solutions:**

1. Reduce batch size:
```yaml
clara:
  batch_compression_size: 4
```

2. Reduce memory token size:
```yaml
clara:
  memory_token_size: 128
```

3. Disable CLARA:
```yaml
clara:
  enabled: false
```

### Issue: Poor Deep Mode Results

**Problem:** Deep mode returns worse results than standard.

**Solutions:**

1. Check memory token quality:
```python
from src.clara import MemoryCompressor

compressor = MemoryCompressor(config, logger)
tokens = compressor.get_tokens()
for token in tokens[:5]:
    print(token.summary)
```

2. Adjust compression threshold:
```yaml
clara:
  compression_threshold: 2048
```

3. Use hybrid mode instead of pure deep:
```yaml
clara:
  use_hybrid_mode: true
```

### Issue: Auto-Switch Wrong Mode

**Problem:** Auto-switch selects wrong retrieval mode.

**Solutions:**

1. Lower threshold for more deep mode:
```yaml
clara:
  auto_switch_threshold: 4096
```

2. Increase threshold for less deep mode:
```yaml
clara:
  auto_switch_threshold: 16384
```

3. Disable auto-switch and manually choose:
```yaml
clara:
  enabled: true
  auto_switch_enabled: false
  default_mode: standard  # or deep
```

---

## Version Notes

| Version | Date | Changes |
|---------|------|---------|
| 4.0.0 | Feb 2025 | Initial CLARA release. Full deep context support. |
| 4.0.1 | Feb 2025 | Added auto-switch. Improved compression. |

---

## Related Documents

- [Backend Architecture](architecture.md) - System overview
- [RAG Pipeline](rag-pipeline.md) - Standard retrieval details
- [Configuration Reference](../configuration/README.md) - Config options
- [API Documentation](../interfaces/api-reference.md) - REST API reference
