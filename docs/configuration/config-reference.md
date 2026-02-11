# Configuration Reference

Complete reference for `config.yaml` settings.

## File Location

```
alp-project/
├── config.yaml          # Main configuration
├── config.example.yaml  # Example with defaults
└── .env                 # Environment variables (optional)
```

## Configuration Sections

### system

Basic system settings.

```yaml
system:
  project_name: "Autonomous Learning Partner"  # Display name
  version: "4.0.0"                            # Version string
  environment: "development"                  # development/production
```

### paths

Directory configuration.

```yaml
paths:
  data_dir: "data"                    # Main data directory
  new_books_dir: "data/new_books"     # Documents to ingest
  chroma_db_dir: "data/chroma_db"     # Vector database
  backups_dir: "data/backups"         # Backup storage
  logs_dir: "logs"                    # Log files
```

**Tip:** Use absolute paths for production:
```yaml
paths:
  data_dir: "/var/lib/alp/data"
```

### model

AI model configuration.

```yaml
model:
  # LLM (Text Generation)
  llm_model_name: "meta-llama/Meta-Llama-3-8B-Instruct"
  llm_temperature: 0.1       # 0.0 = deterministic, 1.0 = creative
  llm_max_tokens: 512        # Max response length
  
  # Embeddings (Vector Search)
  embedding_model_name: "sentence-transformers/all-MiniLM-L6-v2"
  embedding_device: "cpu"    # "cpu" or "cuda"
```

**LLM Models:**

| Model | Size | Speed | Quality | VRAM Needed |
|-------|------|-------|---------|-------------|
| `TinyLlama/TinyLlama-1.1B` | 1.1B | Fastest | Good | 2 GB |
| `meta-llama/Meta-Llama-3-8B-Instruct` | 8B | Fast | Excellent | 16 GB |
| `microsoft/DialoGPT-medium` | 345M | Very Fast | Basic | 1 GB |

**Embedding Device:**
- `"cpu"` - Works on any system (slower)
- `"cuda"` - NVIDIA GPU (10x faster)
- `"mps"` - Apple Silicon (M1/M2/M3)

### chromadb

Vector database settings.

```yaml
chromadb:
  collection_name: "alp_knowledge_base"
  persist_directory: "data/chroma_db"
  distance_metric: "cosine"   # "cosine", "l2", "ip"
```

**Distance Metrics:**
- `cosine` - Best for semantic similarity (recommended)
- `l2` - Euclidean distance
- `ip` - Inner product

### text_processing

Document chunking settings.

```yaml	ext_processing:
  chunk_size: 500        # Characters per chunk
  chunk_overlap: 50      # Overlap between chunks
  min_chunk_size: 100    # Minimum chunk size
  max_chunk_size: 1000   # Maximum chunk size
  separators:           # Where to split text
    - "\n\n"             # Paragraphs
    - "\n"              # Lines
    - ". "              # Sentences
    - " "               # Words
```

**Chunk Size Guidelines:**

| Size | Best For | Retrieval Quality | Speed |
|------|----------|-------------------|-------|
| 200 | Short queries | Medium | Fast |
| 500 | Balanced | Good | Balanced |
| 1000 | Complex topics | Excellent | Slower |

### rag

Retrieval-Augmented Generation settings.

```yaml
rag:
  retrieval_top_k: 5           # Chunks to retrieve
  similarity_threshold: 0.7    # Minimum similarity (0-1)
  strict_mode: true            # Strict fact-checking
  include_citations: true      # Show source citations
  
  # Truth filter (fake citation detection)
  truth_filter:
    enabled: true
    relevance_threshold: 2.5
    keyword_weight: 0.3
    semantic_weight: 0.2
    length_weight: 0.2
    similarity_weight: 0.3
```

**retrieval_top_k:**
- Lower (3-5): Faster, less context
- Higher (10-20): More context, slower

**similarity_threshold:**
- 0.5-0.6: Broad results, may include noise
- 0.7-0.8: Balanced (recommended)
- 0.9+: Very strict, may miss relevant info

### security

Authentication and security.

```yaml
security:
  require_authentication: true
  max_login_attempts: 3
  lockout_duration_seconds: 300
  min_password_length: 8
  require_uppercase: true
  require_lowercase: true
  require_digit: true
  require_special: false
  
  # File locations
  secret_key_path: "./.env"
  password_hash_file: "data/.password_hash"
  audit_log_file: "logs/security_audit.log"
```

### api

API server configuration.

```yaml
api:
  api_key: "${ALP_API_KEY:sk-alp-default}"  # Use env var or default
  host: "0.0.0.0"                           # Bind address
  port: 8000                                # Port number
  
  # CORS (Cross-Origin Resource Sharing)
  allowed_origins:
    - "http://localhost:3000"
    - "http://localhost:3001"
    - "https://yourdomain.com"
```

**Security Note:** Always change the default API key in production!

### logging

Log configuration.

```yaml
logging:
  log_file: "logs/alp.log"
  log_level: "INFO"        # DEBUG, INFO, WARNING, ERROR
  log_format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  
  # Special logs
  failed_processing_log: "logs/failed_processing.txt"
  ingestion_history_file: "logs/ingestion_history.json"
```

**Log Levels:**
- `DEBUG` - Detailed information (development)
- `INFO` - General information (recommended)
- `WARNING` - Warning messages
- `ERROR` - Error messages only

### performance

Performance tuning.

```yaml
performance:
  batch_size: 32           # Documents per batch
  max_workers: 4           # Parallel workers
  timeout_seconds: 300     # Operation timeout
```

**Batch Size Guidelines:**

| Hardware | batch_size | max_workers |
|----------|------------|-------------|
| CPU (4 cores) | 8 | 2 |
| CPU (8 cores) | 16 | 4 |
| GPU (8GB) | 32 | 4 |
| GPU (16GB) | 64 | 8 |

### ingestion

Document processing settings.

```yaml
ingestion:
  supported_formats:
    - ".pdf"
  max_file_size_mb: 100
  skip_existing: true
  pdf_extract_images: false
  pdf_extract_tables: false
  max_retries: 2
  retry_delay_seconds: 5
  continue_on_error: true
  show_progress_bar: true
  log_progress_interval: 10
```

### features

Feature toggles.

```yaml
features:
  consistency_check_enabled: true
  web_crawling_enabled: false
  ocr_enabled: false
  bias_detection_enabled: false
  vision_enabled: true          # PDF to markdown
  audio_enabled: true           # Audio/video transcription
  universal_ingestion: true     # YouTube, audio, video
```

### universal_ingestion

YouTube and media processing.

```yaml
universal_ingestion:
  vision:
    enabled: true
    batch_multiplier: 2
    max_pages: null             # null = all pages
    extract_images: false
    use_gpu: true
    
  audio:
    enabled: true
    whisper_model: "base"       # tiny/base/small/medium/large
    language: null              # null = auto-detect
    task: "transcribe"          # or "translate"
    download_dir: "./data/temp_audio"
    keep_downloads: false
    max_duration_seconds: 7200  # Max 2 hours
    include_timestamps: true
    segment_length: 30
```

**Whisper Models:**

| Model | Speed | Accuracy | VRAM |
|-------|-------|----------|------|
| tiny | Fastest | Basic | 1 GB |
| base | Fast | Good | 1 GB |
| small | Medium | Better | 2 GB |
| medium | Slow | Excellent | 5 GB |
| large | Slowest | Best | 10 GB |

### clara

CLARA deep compression (for large documents).

```yaml
clara:
  enabled: true
  compression_model: "microsoft/DialoGPT-medium"
  deep_collection_name: "alp_deep_knowledge_base"
  compression_threshold: 4096     # Compress docs larger than this
  max_context_length: 10000
  cpu_fallback_enabled: true
  memory_token_size: 256
  batch_compression_size: 8
  compression_quality: 0.85
  auto_switch_threshold: 8192
  use_hybrid_mode: true
```

### pageindex

Hierarchical retrieval (PageIndex).

```yaml
pageindex:
  enabled: true
  top_k_parents: 5              # Parent docs to search
  top_k_children: 10            # Child chunks to return
  fallback_to_flat: true        # Fallback if no parents
  summarization_strategy: "smart_truncate"
  summary_max_length: 1000
```

### code_loader

Code repository ingestion.

```yaml
code_loader:
  enabled: true
  include_code_body: false      # false = docstrings only
  ignored_directories:
    - ".git"
    - "__pycache__"
    - "venv"
    - "node_modules"
  supported_extensions:
    - ".py"
    - ".js"
    - ".ts"
    - ".java"
    - ".md"
```

### tuning

Performance testing configuration.

```yaml
tuning:
  chunk_sizes_to_test:
    - 256
    - 512
    - 1024
  max_tokens_to_test:
    - 256
    - 512
    - 1024
  test_query: "What is this document about?"
  target_retrieval_time_seconds: 5.0
  target_generation_time_seconds: 60.0
  target_total_time_seconds: 65.0
  min_answer_length: 50
  require_punctuation: true
  results_file: "logs/tuning_results.txt"
  config_locked: false
```

### audit

Quality assurance settings.

```yaml
audit:
  truth_check:
    enabled: true
    strict_mode: true
    conflict_threshold: 0.5
    partial_credit_enabled: true
    max_context_length: 4000
    warning_threshold: 1
```

## Environment Variables

Override config.yaml with environment variables:

```bash
# API
export ALP_API_KEY="your-secret-key"

# Paths
export ALP_DATA_DIR="/custom/data/path"
export ALP_LOG_LEVEL="DEBUG"

# Model
export ALP_LLM_MODEL="TinyLlama/TinyLlama-1.1B"
export ALP_EMBEDDING_DEVICE="cuda"

# Performance
export ALP_BATCH_SIZE="64"
export ALP_MAX_WORKERS="8"
```

Use in config.yaml:
```yaml
api:
  api_key: "${ALP_API_KEY:default-value}"
```

## Example Configurations

### Development Config

```yaml
system:
  environment: "development"

logging:
  log_level: "DEBUG"

model:
  llm_model_name: "TinyLlama/TinyLlama-1.1B"
  embedding_device: "cpu"

performance:
  batch_size: 8
  max_workers: 2
```

### Production Config

```yaml
system:
  environment: "production"

logging:
  log_level: "INFO"

model:
  llm_model_name: "meta-llama/Meta-Llama-3-8B-Instruct"
  embedding_device: "cuda"

performance:
  batch_size: 64
  max_workers: 8

security:
  require_authentication: true
  max_login_attempts: 5
```

### Low-Resource Config

```yaml
model:
  llm_model_name: "TinyLlama/TinyLlama-1.1B"
  llm_max_tokens: 256
  embedding_device: "cpu"

text_processing:
  chunk_size: 300
  chunk_overlap: 30

rag:
  retrieval_top_k: 3

performance:
  batch_size: 4
  max_workers: 1
```

## Configuration Validation

Test your configuration:

```bash
# Validate YAML syntax
python -c "import yaml; yaml.safe_load(open('config.yaml'))"

# Test configuration loading
python -c "from src.utils import load_config; load_config()"
```

## Next Steps

👉 [Environment Variables](environment-variables.md) - Complete .env reference
👉 [Security Settings](security.md) - Authentication and access control
👉 [Performance Tuning](performance.md) - Optimize for your hardware
