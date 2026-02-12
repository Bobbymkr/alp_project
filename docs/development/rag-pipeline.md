# RAG Pipeline Deep Dive

This document explains how the Retrieval-Augmented Generation (RAG) system works in ALP.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, Power Users
**Related Documents:** [Architecture](architecture.md), [CLARA System](clara-system.md)

---

## Table of Contents

1. [What is RAG](#what-is-rag)
2. [Document Processing](#document-processing)
3. [Vector Storage](#vector-storage)
4. [Question Answering](#question-answering)
5. [Source Citations](#source-citations)
6. [CLARA Integration](#clara-integration)
7. [Configuration](#configuration)
8. [Troubleshooting](#troubleshooting)

---

## What is RAG

RAG stands for Retrieval-Augmented Generation. It is a method for building question-answering systems.

RAG has two main parts:

**Part 1: Retrieval**
- The system searches a database
- It finds text that is similar to the question
- It returns the most relevant text chunks

**Part 2: Generation**
- The system builds a prompt
- The prompt includes the question and the retrieved text
- A large language model (LLM) generates an answer

### Why ALP Uses RAG

ALP uses RAG for three reasons:

1. **Accuracy**: The LLM only uses information from the documents. This reduces made-up answers.

2. **Transparency**: The system can show sources. Users can verify the answer.

3. **Privacy**: All processing happens locally. No data is sent to external services.

### RAG Process Overview

```
User Question
      |
      v
[Convert to vector]
      |
      v
[Search database]
      |
      v
[Get similar chunks]
      |
      v
[Build prompt]
      |
      v
[Generate answer]
      |
      v
[Add sources]
      |
      v
Return response
```

---

## Document Processing

Document processing prepares files for storage and retrieval.

### Step 1: File Detection

The system watches these directories:
- data/new_books/ - New PDFs to ingest
- documents/pdfs/ - Uploaded PDFs
- data/temp_audio/ - Downloaded YouTube audio

File types supported:
- .pdf (standard)
- .pdf (vision-based with layout)
- .mp3, .wav, .m4a (audio)
- .mp4, .avi, .mkv (video)
- YouTube URLs

### Step 2: Text Extraction

**PDF Files**

Standard extraction (PyMuPDF):
```python
import fitz

doc = fitz.open(pdf_path)
text = ""
for page in doc:
    text += page.get_text()
```

Vision extraction (for complex layouts):
```python
from src.ingestion.vision_loader import VisionPDFLoader

loader = VisionPDFLoader(config, logger)
text = loader.load(pdf_path, use_vision=True)
```

**Audio and Video Files**

Uses OpenAI Whisper for transcription:
```python
from src.ingestion.audio_loader import AudioVideoLoader

loader = AudioVideoLoader(config, logger)
text = loader.load(file_path)
```

### Step 3: Text Chunking

Text is split into smaller pieces called chunks.

**Why chunking?**
- LLMs have a limit on input size
- Smaller chunks = more precise retrieval
- Too large = includes irrelevant information

**Default settings:**
```yaml
text_processing:
  chunk_size: 500
  chunk_overlap: 50
  min_chunk_size: 100
  max_chunk_size: 1000
```

**Chunking algorithm:**
```python
def create_chunks(text, chunk_size=500, overlap=50):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        # Find a good break point
        if end < len(text):
            # Try to break at a sentence
            for separator in ['\n\n', '\n', '. ', ' ']:
                last_sep = text[start:end].rfind(separator)
                if last_sep > chunk_size // 2:
                    end = start + last_sep + 1
                    break

        chunk = text[start:end].strip()
        chunks.append(chunk)

        # Move start position (accounting for overlap)
        start = end - overlap

    return chunks
```

**Separators used (in order):**
1. Double newline (paragraph break)
2. Single newline (line break)
3. Period + space (sentence break)
4. Space (word break)

### Step 4: Metadata Extraction

Each chunk gets metadata:

```python
metadata = {
    "file_path": "/path/to/document.pdf",
    "file_name": "document.pdf",
    "file_hash": "abc123...",
    "pages": 25,
    "page_number": 5,
    "title": "Document Title",
    "author": "Author Name",
    "chunk_index": 3,
    "total_chunks": 50,
    "source_type": "pdf"
}
```

---

## Vector Storage

Vectors are stored in ChromaDB.

### What is a Vector

A vector is a list of numbers. It represents the meaning of text.

Example:
```
Text: "The cat sat on the mat"
Vector: [0.1, -0.3, 0.5, ...]  # 384 numbers
```

Similar text has similar vectors.

### Embedding Generation

The system uses sentence-transformers:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')

# Generate embedding for a chunk
text = "This is a sample chunk"
vector = model.encode(text)
```

**Default embedding model:**
- Name: sentence-transformers/all-MiniLM-L6-v2
- Dimensions: 384
- Device: CPU (configurable to CUDA)

### ChromaDB Configuration

```yaml
chromadb:
  collection_name: alp_knowledge_base
  persist_directory: data/chroma_db
  distance_metric: cosine
```

**Collection structure:**
```
Collection: alp_knowledge_base
  |
  |-- Document 1
  |    |-- Chunk 1 (vector + metadata)
  |    |-- Chunk 2 (vector + metadata)
  |    |-- ...
  |
  |-- Document 2
  |    |-- Chunk 1 (vector + metadata)
  |    |-- ...
  |
  ...
```

### Adding Documents

```python
from src.ingestion.chromadb_manager import ChromaDBManager

manager = ChromaDBManager(config, logger)

# Add chunks to database
manager.add_documents(
    texts=["chunk 1 text", "chunk 2 text"],
    metadatas=[{}, {}],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]]
)
```

### Searching

```python
# Search for similar chunks
results = collection.query(
    query_texts=["user question"],
    n_results=5
)
```

**Retrieval settings:**
```yaml
rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
```

---

## Question Answering

The question answering process has five steps.

### Step 1: Query Processing

The user question is cleaned:

```python
def clean_query(question):
    # Remove extra whitespace
    question = ' '.join(question.split())

    # Remove special characters
    question = re.sub(r'[^\w\s?]', '', question)

    return question
```

### Step 2: Query Embedding

The question is converted to a vector:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')
query_vector = model.encode([question])
```

### Step 3: Vector Search

The system searches for similar chunks:

```python
results = collection.query(
    query_texts=[question],
    n_results=5
)

# Results include:
# - documents (text chunks)
# - metadatas (source info)
# - distances (similarity scores)
# - ids (chunk identifiers)
```

**Filtering options:**
```python
# Filter by file type
results = collection.query(
    query_texts=[question],
    n_results=5,
    where={"source_type": "pdf"}
)

# Filter by specific document
results = collection.query(
    query_texts=[question],
    n_results=5,
    where={"file_path": "/path/to/document.pdf"}
)
```

### Step 4: Prompt Building

A prompt is built with the question and retrieved chunks:

```
You are a helpful assistant. Use the following context to answer the question.
If the answer is not in the context, say "I don't know."

Context:
---
Chunk 1 (from document.pdf, page 3)
The mitochondria is the powerhouse of the cell.
---

Question:
What is the mitochondria?

Answer:
```

### Step 5: Answer Generation

The LLM generates an answer:

```python
from langchain.llms import LlamaCpp

llm = LlamaCpp(model_path="llama3.bin")
answer = llm(prompt)
```

**Generation settings:**
```yaml
model:
  llm_model_name: meta-llama/Meta-Llama-3-8B-Instruct
  llm_temperature: 0.1
  llm_max_tokens: 512
```

---

## Source Citations

The system tracks sources for every answer.

### How Sources Are Tracked

Each chunk has metadata:
```python
metadata = {
    "file_path": "/path/to/document.pdf",
    "file_name": "document.pdf",
    "page_number": 5,
    "chunk_index": 2,
    "relevance_score": 0.85
}
```

### Source Response Format

API response includes sources:

```json
{
  "question": "What is machine learning?",
  "answer": "Machine learning is a branch of AI...",
  "sources": [
    {
      "file": "ml_basics.pdf",
      "page": 3,
      "relevance": 0.92
    },
    {
      "file": "neural_networks.pdf",
      "page": 12,
      "relevance": 0.78
    }
  ],
  "metadata": {
    "chunks_used": 3,
    "retrieval_time": 0.05,
    "generation_time": 1.2
  }
}
```

### Relevance Scoring

Similarity is calculated using cosine distance:

```python
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

def calculate_relevance(query_vector, chunk_vectors):
    scores = cosine_similarity([query_vector], chunk_vectors)[0]
    return scores
```

Scores range from 0 to 1:
- 0.9 to 1.0: Very similar
- 0.7 to 0.9: Similar
- 0.5 to 0.7: Somewhat similar
- Below 0.5: Not relevant (filtered out)

---

## CLARA Integration

CLARA adds deep context retrieval to the standard RAG system.

### Standard vs Deep Retrieval

**Standard retrieval:**
- Searches alp_knowledge_base collection
- Uses basic chunking
- Fast response

**Deep retrieval:**
- Searches alp_deep_knowledge_base collection
- Uses compressed memory tokens
- Slower but more context

### When to Use Each

Use standard for:
- Simple factual questions
- Quick queries
- When speed is important

Use deep for:
- Complex questions
- Questions requiring multiple documents
- When accuracy is critical

### CLARA Configuration

```yaml
clara:
  enabled: true
  compression_model: microsoft/DialoGPT-medium
  deep_collection_name: alp_deep_knowledge_base
  compression_threshold: 4096
  max_context_length: 10000
  auto_switch_threshold: 8192
  use_hybrid_mode: true
```

See [CLARA Deep Context System](clara-system.md) for full details.

---

## Configuration

### Complete RAG Configuration

```yaml
model:
  llm_model_name: meta-llama/Meta-Llama-3-8B-Instruct
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2
  embedding_device: cpu

text_processing:
  chunk_size: 500
  chunk_overlap: 50
  min_chunk_size: 100
  max_chunk_size: 1000
  separators:
    - '\n\n'
    - '\n'
    - '. '
    - ' '

chromadb:
  collection_name: alp_knowledge_base
  persist_directory: data/chroma_db
  distance_metric: cosine

rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
  strict_mode: true
  include_citations: true
```

### Tuning Parameters

| Parameter | Default | Range | Effect |
|-----------|---------|-------|--------|
| chunk_size | 500 | 256-2048 | Larger = more context but slower |
| chunk_overlap | 50 | 0-200 | Larger = better continuity |
| retrieval_top_k | 5 | 1-20 | More = more context but slower |
| similarity_threshold | 0.7 | 0.0-1.0 | Higher = stricter filtering |

---

## Troubleshooting

### Issue: Poor Answer Quality

**Problem:** Answers are not accurate or miss important information.

**Solutions:**

1. Increase chunk overlap:
```yaml
text_processing:
  chunk_overlap: 100
```

2. Increase retrieval count:
```yaml
rag:
  retrieval_top_k: 10
```

3. Lower similarity threshold:
```yaml
rag:
  similarity_threshold: 0.5
```

4. Use smaller chunks:
```yaml
text_processing:
  chunk_size: 256
```

### Issue: Slow Retrieval

**Problem:** Queries take too long.

**Solutions:**

1. Use GPU for embeddings:
```yaml
model:
  embedding_device: cuda
```

2. Reduce chunk size:
```yaml
text_processing:
  chunk_size: 256
```

3. Reduce retrieval count:
```yaml
rag:
  retrieval_top_k: 3
```

### Issue: Missing Context

**Problem:** Important information is not found.

**Solutions:**

1. Check chunk boundaries. The information might be split between chunks.

2. Increase chunk size:
```yaml
text_processing:
  chunk_size: 1000
```

3. Disable strict mode:
```yaml
rag:
  strict_mode: false
```

4. Enable CLARA deep retrieval for complex questions.

### Issue: Hallucinations

**Problem:** LLM makes up information not in documents.

**Solutions:**

1. Enable strict mode:
```yaml
rag:
  strict_mode: true
```

2. Lower temperature:
```yaml
model:
  llm_temperature: 0.1
```

3. Increase retrieval count to provide more context.

4. Enable source verification:
```yaml
audit:
  truth_check:
    enabled: true
```

### Issue: Duplicate Results

**Problem:** Same source appears multiple times.

**Solutions:**

1. Enable deduplication:
```yaml
rag:
  deduplicate: true
```

2. Increase similarity threshold:
```yaml
rag:
  similarity_threshold: 0.8
```

### Issue: No Results Found

**Problem:**.

**Solutions:**

1. Check if Query returns no chunks documents are ingested:
```python
from src.analytics import get_system_health

health = get_system_health("config.yaml", logger)
print(health["document_count"])
```

2. Check file format support:
```yaml
ingestion:
  supported_formats:
    - .pdf
```

3. Lower similarity threshold:
```yaml
rag:
  similarity_threshold: 0.3
```

---

## Version Notes

| Version | Date | Changes |
|---------|------|---------|
| 4.0.0 | Feb 2025 | Added CLARA integration. Improved chunking. |
| 3.0.0 | Jan 2025 | Added PageIndex. Improved source tracking. |
| 2.0.0 | Dec 2024 | Added vision processing. Improved embeddings. |
| 1.0.0 | Nov 2024 | Initial RAG implementation. |

---

## Related Documents

- [Backend Architecture](architecture.md) - System overview
- [CLARA Deep Context System](clara-system.md) - Deep retrieval
- [Configuration Reference](../configuration/README.md) - Config options
- [API Documentation](../interfaces/api-reference.md) - REST API reference
