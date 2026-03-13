# ALP Ingestion Guide

## Overview

ALP supports multiple document and media types through its ingestion system. This guide covers all supported formats, loaders, and configuration options.

**Location**: `src/ingestion/`

---

## Supported Formats

| Source Type | Format | Processing | Transcription |
|-------------|--------|------------|---------------|
| PDF (standard) | .pdf | PyMuPDF | No |
| PDF (vision) | .pdf | DeepSeek/MinerU/Marker | No |
| YouTube | URL | yt-dlp + Whisper | Yes |
| Audio | .mp3, .wav, .m4a, .flac, .aac, .ogg, .wma | Whisper | Yes |
| Video | .mp4, .avi, .mkv, .mov, .webm, .flv, .wmv | yt-dlp + Whisper | Yes |
| Code | .py, .js, .ts, .java, .md | AST parsing | No |

---

## Universal Ingestion

The Universal Loader (`src/ingestion/pipeline.py`) auto-detects source type and routes to the appropriate loader.

### Usage

```python
from src.ingestion.pipeline import UniversalLoader

loader = UniversalLoader(config, logger)

# Auto-detect and process
result = loader.load("document.pdf")
result = loader.load("https://youtube.com/watch?v=...")
result = loader.load("audio.mp3")
```

---

## PDF Ingestion

### Standard PDF Processing

Uses PyMuPDF for text extraction.

```yaml
# config.yaml
ingestion:
  supported_formats:
    - .pdf
  pdf_extract_images: false
  pdf_extract_tables: false
```

**Process**:
1. Load PDF with PyMuPDF
2. Extract text page by page
3. Preserve basic formatting

### Vision PDF Processing

Layout-preserving PDF to Markdown conversion for complex documents.

#### Supported Vision Loaders

| Loader | Best For | Hardware | Accuracy |
|--------|----------|----------|----------|
| **DeepSeek-OCR-2** | Complex layouts, tables | GPU 6GB+ | Highest |
| **MinerU** | All complex PDFs | CPU/GPU | High |
| **Marker** | Legacy support | CPU/GPU | Medium |

#### Configuration

```yaml
# config.yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "mineru"  # auto, mineru, deepseek, marker
    
  loaders:
    mineru:
      enabled: true
      batch_multiplier: 2
      use_gpu: true
      
    deepseek:
      enabled: true
      model_name: "deepseek-ai/DeepSeek-OCR-2"
      device: "auto"  # cuda, cpu, auto
      max_new_tokens: 4096
      
    marker:
      enabled: false  # Deprecated
```

#### Hardware Selection Logic

```
┌─────────────────┐
│  Check Hardware │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌───────┐ ┌────────┐
│ GPU   │ │ CPU    │
│Found? │ │Only?   │
└───┬───┘ └───┬────┘
    │         │
    ▼         ▼
┌───────────────┐
│ VRAM >= 6GB? │
└─────┬─────────┘
   ┌──┴──┐
   │Yes  │No
   ▼     ▼
DeepSeek MinerU
```

---

## YouTube Ingestion

Downloads audio and transcribes with Whisper.

### Process

```
YouTube URL
    │
    ▼
┌─────────────────┐
│   yt-dlp       │──── Download audio only
│  (audio only)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Whisper       │──── Transcription
│  (transcribe)  │
└────────┬────────┘
         │
         ▼
    Text Output
```

### Configuration

```yaml
# config.yaml
universal_ingestion:
  audio:
    enabled: true
    whisper_model: base  # tiny, base, small, medium, large
    language: null  # null = auto-detect
    task: transcribe  # transcribe or translate
    
    # YouTube specific
    youtube_audio_quality: 192  # kbps
    max_duration_seconds: 7200  # 2 hours
    
    # Output
    include_timestamps: true
    segment_length: 30
```

### Whisper Model Comparison

| Model | Size | Speed | Accuracy | VRAM |
|-------|------|-------|----------|------|
| tiny | 39M | Fastest | Low | ~1GB |
| base | 74M | Fast | Medium | ~1GB |
| small | 244M | Medium | Good | ~2GB |
| medium | 769M | Slow | Very Good | ~5GB |
| large | 1550M | Slowest | Best | ~10GB |

### Usage

```python
from src.ingestion.audio_loader import AudioVideoLoader

loader = AudioVideoLoader(config)

# YouTube
result = loader.load_youtube("https://youtube.com/watch?v=...")
print(result.transcription)
```

---

## Audio File Ingestion

Transcribes local audio files.

### Supported Formats

- `.mp3` - MPEG Audio Layer 3
- `.wav` - Waveform Audio File
- `.m4a` - MPEG-4 Audio
- `.flac` - Free Lossless Audio Codec
- `.aac` - Advanced Audio Coding
- `.ogg` - Ogg Vorbis
- `.wma` - Windows Media Audio

### Usage

```python
# Process local audio
result = loader.load_audio("lecture.mp3")
print(result.transcription)

# With specific language
result = loader.load_audio("lecture.mp3", language="en")
```

---

## Video File Ingestion

Extracts audio and transcribes.

### Supported Formats

- `.mp4` - MPEG-4 Part 14
- `.avi` - Audio Video Interleave
- `.mkv` - Matroska Video
- `.mov` - QuickTime File Format
- `.webm` - WebM
- `.flv` - Flash Video
- `.wmv` - Windows Media Video

### Usage

```python
# Process video
result = loader.load_video("presentation.mp4")
print(result.transcription)
```

---

## Code Repository Ingestion

Parses code repositories for documentation and insights.

### Supported Languages

- `.py` - Python
- `.js` - JavaScript
- `.ts` - TypeScript
- `.java` - Java
- `.md` - Markdown

### Configuration

```yaml
# config.yaml
code_loader:
  enabled: true
  include_code_body: false  # Only docstrings/comments
  
  ignored_directories:
    - ".git"
    - "__pycache__"
    - "venv"
    - "node_modules"
    - "dist"
    - "build"
```

### Process

```
Repository
    │
    ▼
┌─────────────────┐
│  Walk Directory │──── Parse file tree
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Parse Files    │──── AST/Regex extraction
│  (per language)│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Extract        │──── Functions, Classes,
│  Documentation  │    Comments, Docstrings
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Chunk & Embed  │
└─────────────────┘
```

### Usage

```python
from src.ingestion.code_loader import CodeLoader

loader = CodeLoader(config)

result = loader.load_repository("/path/to/repo")
print(f"Extracted {len(result.docs)} documentation pieces")
```

---

## Text Chunking

After extraction, text is split into chunks for embedding.

### Configuration

```yaml
# config.yaml
text_processing:
  chunk_size: 500
  chunk_overlap: 50
  min_chunk_size: 100
  max_chunk_size: 1000
  
  separators:
    - "\n\n"
    - "\n"
    - ". "
    - " "
    - ""
```

### Chunking Strategy

```
Text Document
    │
    ▼
┌─────────────────┐
│  Split by       │──── Uses separators in order
│  Separators     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Merge Small    │──── min_chunk_size check
│  Chunks        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Add Overlap    │──── chunk_overlap chars
│  to Chunks     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Final Chunks   │
└─────────────────┘
```

---

## Embedding Generation

### Configuration

```yaml
# config.yaml
model:
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2
  embedding_device: cpu  # cpu or cuda
```

### Supported Embedding Models

| Model | Dimensions | Speed | Quality |
|-------|------------|-------|---------|
| all-MiniLM-L6-v2 | 384 | Fast | Good |
| all-mpnet-base-v2 | 768 | Medium | Better |
| bge-large-en-v1.5 | 1024 | Slow | Best |

### Process

```
Text Chunks
    │
    ▼
┌─────────────────┐
│  Sentence       │──── Load model
│  Transformers   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Generate       │──── Vector embeddings
│  Embeddings    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Store in       │──── ChromaDB
│  ChromaDB       │
└─────────────────┘
```

---

## ChromaDB Storage

### Configuration

```yaml
# config.yaml
chromadb:
  collection_name: alp_knowledge_base
  persist_directory: data/chroma_db
  distance_metric: cosine  # cosine, euclidean, manhattan
```

### Collection Schema

```python
{
    "ids": ["chunk_1", "chunk_2", ...],
    "embeddings": [[0.1, 0.2, ...], ...],
    "documents": ["text content", ...],
    "metadatas": [
        {
            "source": "document.pdf",
            "page": 3,
            "chunk_index": 5,
            "source_type": "pdf"
        },
        ...
    ]
}
```

---

## CLARA Deep Context

For large documents (50+ pages), ALP uses CLARA (Composed Large-document Retrieval Architecture).

### Configuration

```yaml
# config.yaml
clara:
  enabled: true
  compression_model: microsoft/DialoGPT-medium
  deep_collection_name: alp_deep_knowledge_base
  compression_threshold: 4096
  max_context_length: 10000
  cpu_fallback_enabled: true
```

### How It Works

```
User Query (for large doc)
    │
    ▼
┌─────────────────────────────┐
│  Query Complexity Analysis  │
│  (word count, specificity) │
└──────────────┬──────────────┘
               │
     ┌─────────┴─────────┐
     │                   │
     ▼                   ▼
┌─────────────┐    ┌─────────────────┐
│ Simple?     │    │ Complex?        │
│ Standard    │    │ CLARA Deep      │
│ Retrieval   │    │ Retrieval       │
└─────────────┘    └─────────────────┘
     │                   │
     └─────────┬─────────┘
               │
               ▼
         Final Answer
```

---

## Async Pipeline

For improved performance, ALP supports async ingestion.

### Configuration

```yaml
# config.yaml
performance:
  batch_size: 32
  max_workers: 4
  timeout_seconds: 300
```

### Usage

```python
from src.ingestion.async_pipeline import AsyncIngestionPipeline

pipeline = AsyncIngestionPipeline(config, logger)

# Process multiple files concurrently
results = await pipeline.process_batch([
    "doc1.pdf",
    "doc2.pdf",
    "audio.mp3"
])
```

---

## Error Handling

### Retry Configuration

```yaml
# config.yaml
ingestion:
  max_retries: 2
  retry_delay_seconds: 5
  continue_on_error: true
```

### Error Types

| Error | Cause | Handling |
|-------|-------|----------|
| `ExtractionError` | Cannot extract text | Retry, then skip |
| `EmbeddingError` | Model failure | Retry with fallback |
| `StorageError` | ChromaDB issue | Retry, then fail |
| `TimeoutError` | Processing took too long | Increase timeout |

---

## Logging

### Ingestion Logs

```
logs/
├── alp.log                    # Main application log
├── ingestion_history.json     # Processing history
└── failed_processing.txt     # Failed files
```

### Log Entry Format

```json
{
  "timestamp": "2026-03-13T10:00:00",
  "file": "document.pdf",
  "status": "success",
  "chunks": 45,
  "processing_time": 12.3,
  "error": null
}
```

---

## CLI Usage

### Ingest Documents

```bash
# Via main menu
alp
# Select option 1: Ingest New Books

# Via command line
alp --ingest-only

# Process specific directory
alp --ingest --dir data/my_documents
```

### Universal Ingest via API

```bash
# Upload PDF
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: your-key" \
  -F "file=@document.pdf"

# Ingest YouTube
curl -X POST http://localhost:8000/ingest_media \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"source": "https://youtube.com/watch?v=...", "source_type": "youtube"}'
```

---

## Performance Tips

### 1. Use GPU for Embeddings
```yaml
model:
  embedding_device: cuda
```

### 2. Enable Vision Only for Complex PDFs
```yaml
universal_ingestion:
  vision:
    primary_loader: "auto"  # Automatically selects based on complexity
```

### 3. Use Smaller Whisper Model for Speed
```yaml
universal_ingestion:
  audio:
    whisper_model: base  # tiny, base, small, medium, large
```

### 4. Adjust Chunk Size
```yaml
text_processing:
  chunk_size: 512  # Smaller = faster, larger = more context
```

### 5. Enable Caching
```yaml
performance:
  query_cache_ttl: 300  # Cache retrieval results
```

---

## Troubleshooting

### "ChromaDB not found"
```bash
# Add documents to data/new_books/
# Run: alp --ingest-only
```

### "Whisper model not found"
```bash
# Install whisper
pip install openai-whisper
```

### "YouTube download failed"
```bash
# Install yt-dlp
pip install yt-dlp
# Or: pip install yt-dlp[curl-cffi]
```

### "Out of memory"
```yaml
# Reduce batch size
performance:
  batch_size: 8

# Use CPU for embeddings
model:
  embedding_device: cpu
```

---

## Summary

| Source | Loader | Output | Config Section |
|--------|--------|--------|----------------|
| PDF (text) | PyMuPDF | Text | `ingestion` |
| PDF (vision) | DeepSeek/MinerU | Markdown | `universal_ingestion.vision` |
| YouTube | yt-dlp + Whisper | Transcription | `universal_ingestion.audio` |
| Audio | Whisper | Transcription | `universal_ingestion.audio` |
| Video | yt-dlp + Whisper | Transcription | `universal_ingestion.audio` |
| Code | AST Parser | Docs | `code_loader` |
