# ALP Quick Start Guide with Enhanced Vision Features

Complete guide to run ALP with the new EnhancedVisionPDFLoader features.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Running ALP](#running-alp)
5. [Using Enhanced Features](#using-enhanced-features)
6. [Verification](#verification)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements
- **OS**: Windows, Linux, or macOS
- **RAM**: 8GB minimum (16GB+ recommended for large documents)
- **Storage**: 5GB+ free space for models and data
- **Python**: 3.8 or higher
- **Optional**: NVIDIA GPU with CUDA (speeds up processing)

### Required Dependencies

```bash
# Core dependencies (you likely already have these)
pip install pymupdf>=1.23.0          # PDF processing
pip install marker-pdf>=0.2.0        # Layout-preserving PDF conversion
pip install langchain>=0.1.0         # Text chunking
pip install sentence-transformers>=2.2.0  # Embeddings
pip install chromadb>=0.4.0          # Vector database
pip install transformers>=4.30.0     # AI models

# Optional: For figure descriptions only
pip install pillow>=9.0.0            # Image processing
pip install torch>=2.0.0             # Deep learning (for figure descriptions)
```

---

## Installation

### Step 1: Clone/Navigate to Project

```bash
# If you haven't already
cd C:\Users\Admin\Onedrive\Desktop\alp_project

# Or wherever your ALP project is located
cd /path/to/alp_project
```

### Step 2: Install/Update Dependencies

```bash
# Install core dependencies
pip install pymupdf marker-pdf langchain sentence-transformers chromadb transformers

# Optional: For figure descriptions (slower, but describes charts/images)
pip install pillow torch

# If you have a requirements.txt
pip install -r requirements.txt
```

### Step 3: Verify Installation

```bash
# Test the enhanced loader
python -c "from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader; print('✓ Enhanced loader imported successfully')"

# Test integration
python test_integration_enhanced_vision.py
```

---

## Configuration

### Step 1: Copy Configuration

Create or update your `config.yaml` file:

```bash
# Copy the template
copy config_enhanced_vision.yaml config.yaml

# Or on Linux/Mac:
cp config_enhanced_vision.yaml config.yaml
```

### Step 2: Edit Configuration

Open `config.yaml` and customize:

```yaml
# Basic ALP settings
model:
  embedding_device: cpu  # or 'cuda' if you have GPU
  llm_model: "TinyLlama/TinyLlama-1.1B-Chat-v1.0"  # or your preferred model

# Enhanced Vision Settings (NEW!)
universal_ingestion:
  vision:
    # Basic settings
    batch_multiplier: 2
    max_pages: null        # null = no limit
    
    # Enhanced Features (enable/disable as needed)
    enable_table_parsing: true           # Extract tables as structured data
    enable_figure_descriptions: false    # Describe images (slow, requires torch)
    enable_smart_chunking: true          # Preserve document structure
    enable_quality_metrics: true         # Track extraction quality
    
    # Vision model (only used if enable_figure_descriptions=true)
    vision_model: "microsoft/git-base-coco"
    
    # Force vision mode
    force_vision_mode: false

# Other ALP settings...
features:
  universal_ingestion: true
  clara_enabled: true
```

### Configuration Presets

#### Preset 1: General Documents (Default)
```yaml
enable_table_parsing: true
enable_figure_descriptions: false
enable_smart_chunking: true
enable_quality_metrics: true
```
*Fast, great for most PDFs*

#### Preset 2: Academic/Scientific Papers
```yaml
enable_table_parsing: true
enable_figure_descriptions: true
enable_smart_chunking: true
enable_quality_metrics: true
```
*Slower but understands charts and diagrams*

#### Preset 3: Fast Batch Processing
```yaml
enable_table_parsing: false
enable_figure_descriptions: false
enable_smart_chunking: true
enable_quality_metrics: true
```
*Maximum speed, basic features*

#### Preset 4: Maximum Quality
```yaml
enable_table_parsing: true
enable_figure_descriptions: true
enable_smart_chunking: true
enable_quality_metrics: true
batch_multiplier: 1  # Lower = more accurate
```
*Slowest but highest quality*

---

## Running ALP

### Method 1: CLI Interface (Recommended for Testing)

```bash
# Start ALP
python -m src.main

# Or if you have it installed as a package
alp
```

You'll see:
```
🚀 ALP - Autonomous Learning Partner
Version: 4.0.0
...
UniversalLoader initialized (with enhanced vision support)

📝 Enter your question (or 'quit' to exit):
```

### Method 2: Process Documents Only

```bash
# Add PDFs to data/new_books/ first
mkdir -p data/new_books
copy your_document.pdf data/new_books/

# Process documents
python -m src.main --ingest-only
```

### Method 3: API Server

```bash
# Start API server
python -m src.main --api

# Or directly
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

Access API docs at: http://localhost:8000/docs

---

## Using Enhanced Features

### Example 1: Load PDF with Enhanced Vision

```python
from src.ingest import UniversalLoader
import logging

# Setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load config
import yaml
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Initialize loader (automatically uses enhanced vision)
loader = UniversalLoader(config, logger)

# Load PDF
text = loader.load("data/new_books/my_document.pdf", use_vision=True)

print(f"Extracted {len(text)} characters")
```

### Example 2: Access Quality Metrics

```python
# After loading a PDF...
text = loader.load("document.pdf", use_vision=True)

# Get quality metrics (NEW!)
quality = loader.get_last_extraction_quality()

if quality:
    print(f"📊 Extraction Quality Report:")
    print(f"   Confidence: {quality.confidence_score:.1%}")
    print(f"   Pages: {quality.pages_with_content}/{quality.total_pages}")
    print(f"   Tables: {quality.tables_found} found, {quality.tables_parsed} parsed")
    print(f"   Images: {quality.images_found} found, {quality.images_described} described")
    
    if quality.warnings:
        print(f"   ⚠️  Warnings: {quality.warnings}")
```

### Example 3: Work with Extracted Tables

```python
# Get extracted tables (NEW!)
tables = loader.get_last_tables()

print(f"Found {len(tables)} tables")

for i, table in enumerate(tables, 1):
    print(f"\nTable {i}:")
    print(f"  Headers: {table.headers}")
    print(f"  Rows: {len(table.rows)}")
    
    # Print as formatted text
    print("\n  Formatted:")
    print(table.to_text())
    
    # Get semantic chunks for RAG
    print("\n  Semantic chunks:")
    for chunk in table.to_semantic_chunks()[:3]:
        print(f"    - {chunk[:80]}...")
```

### Example 4: Smart Chunking for RAG

```python
# Get semantic chunks that preserve structure
text = loader.load("document.pdf", use_vision=True)

# Access the vision loader for smart chunking
if loader.vision_loader:
    chunks = loader.vision_loader.get_semantic_chunks(
        text, 
        chunk_size=1000,      # Characters per chunk
        chunk_overlap=200     # Overlap between chunks
    )
    
    print(f"Created {len(chunks)} semantic chunks")
    
    for i, chunk in enumerate(chunks[:3], 1):
        print(f"\nChunk {i} ({len(chunk)} chars):")
        print(chunk[:200] + "...")
```

---

## Verification

### Test 1: Run Demo

```bash
# See features in action
python demo_enhanced_vision.py
```

Expected output:
```
============================================================
EnhancedVisionPDFLoader Feature Demonstration
============================================================

1. [OK] Structured table extraction with semantic chunking
2. [OK] Smart chunking preserving document structure
3. [OK] Text post-processing and cleanup
4. [OK] Quality metrics and confidence scoring

...

[OK] Found 2 tables
[OK] Created 3 semantic chunks
[OK] Extraction confidence: 91.0%
```

### Test 2: Integration Test

```bash
# Verify integration works
python test_integration_enhanced_vision.py
```

Expected: `All tests PASSED!`

### Test 3: Process a Real PDF

```bash
# 1. Add a test PDF
mkdir -p data/new_books
copy your_test_document.pdf data/new_books/

# 2. Run with logging to see enhanced features
python -c "
import logging
logging.basicConfig(level=logging.INFO)
from src.ingest import UniversalLoader
import yaml

with open('config.yaml') as f:
    config = yaml.safe_load(f)

loader = UniversalLoader(config, logging.getLogger())
text = loader.load('data/new_books/your_test_document.pdf', use_vision=True)

quality = loader.get_last_extraction_quality()
print(f'\\nConfidence: {quality.confidence_score:.1%}')
print(f'Tables: {quality.tables_found}')
"
```

You should see:
```
INFO: Loading PDF with enhanced vision mode: data/new_books/your_test_document.pdf
INFO: Extraction confidence: 95.2%
INFO: Tables found: 3, parsed: 3
```

---

## Troubleshooting

### Issue 1: "marker-pdf not available"

**Error:**
```
WARNING: marker-pdf not available. Vision mode will not work.
```

**Solution:**
```bash
pip install marker-pdf>=0.2.0
```

### Issue 2: Import Errors

**Error:**
```
ImportError: cannot import name 'EnhancedVisionPDFLoader'
```

**Solution:**
```bash
# Make sure you're in the project root
cd C:\Users\Admin\Onedrive\Desktop\alp_project

# Install in development mode
pip install -e .

# Or add to PYTHONPATH
set PYTHONPATH=%PYTHONPATH%;C:\Users\Admin\Onedrive\Desktop\alp_project
```

### Issue 3: CUDA/GPU Issues

**Error:**
```
CUDA out of memory
```

**Solution:**
Edit `config.yaml`:
```yaml
model:
  embedding_device: cpu  # Use CPU instead
```

### Issue 4: Slow Processing

**Problem:** Processing is too slow

**Solution:**
1. Disable figure descriptions:
```yaml
enable_figure_descriptions: false
```

2. Increase batch size:
```yaml
batch_multiplier: 4  # Higher = faster but more memory
```

3. Limit pages:
```yaml
max_pages: 50  # Process only first 50 pages
```

### Issue 5: Low Quality Scores

**Problem:** Confidence score below 60%

**Possible causes:**
- Scanned/image PDFs (not text-based)
- Corrupted PDF files
- Complex layouts

**Solutions:**
1. Check if PDF is text-based:
```bash
python -c "
import fitz
doc = fitz.open('your.pdf')
print('Page 1 text:', doc[0].get_text()[:200])
"
```

2. Enable force vision mode:
```yaml
force_vision_mode: true
```

3. Use OCR for scanned documents (requires additional setup)

### Issue 6: Tables Not Extracted

**Problem:** `tables_found: 0` but document has tables

**Solution:**
Check table format in extracted text:
```python
text = loader.load("document.pdf", use_vision=True)
print(text[:2000])  # Look for | column | headers |
```

Tables must be in markdown format:
```
| Header 1 | Header 2 |
|----------|----------|
| Data 1   | Data 2   |
```

### Getting Help

1. Check logs: Look for `INFO` and `WARNING` messages
2. Run demo: `python demo_enhanced_vision.py`
3. Run tests: `python test_integration_enhanced_vision.py`
4. Enable debug logging:
```yaml
logging:
  level: DEBUG
```

---

## Performance Tips

### For Speed
```yaml
enable_table_parsing: false
enable_figure_descriptions: false
batch_multiplier: 4
```

### For Quality
```yaml
enable_table_parsing: true
enable_figure_descriptions: true
batch_multiplier: 1
```

### For Large Documents (100+ pages)
```yaml
max_pages: 100  # Process in chunks
enable_figure_descriptions: false  # Too slow for large docs
```

---

## Next Steps

1. ✅ Run `python demo_enhanced_vision.py` to see features
2. ✅ Copy `config_enhanced_vision.yaml` settings to your `config.yaml`
3. ✅ Add a PDF to `data/new_books/` and run ALP
4. ✅ Check quality metrics with `loader.get_last_extraction_quality()`
5. ✅ Experiment with different configuration presets

**You're now running ALP with industry-leading document understanding!**

---

## Quick Reference

### Key Commands
```bash
# Run ALP CLI
python -m src.main

# Process documents only
python -m src.main --ingest-only

# Run API server
python -m src.main --api

# Test enhanced features
python demo_enhanced_vision.py

# Verify integration
python test_integration_enhanced_vision.py
```

### Key Configuration Options
```yaml
enable_table_parsing: true/false      # Extract tables as data
enable_figure_descriptions: true/false # Describe images (slow)
enable_smart_chunking: true/false     # Preserve structure
enable_quality_metrics: true/false    # Track confidence
```

### Key Methods
```python
loader.load("doc.pdf", use_vision=True)        # Load with enhanced vision
loader.get_last_extraction_quality()            # Get quality metrics
loader.get_last_tables()                        # Get extracted tables
loader.vision_loader.get_semantic_chunks(text)  # Smart chunking
```

---

**Happy Learning with ALP! 🚀**
