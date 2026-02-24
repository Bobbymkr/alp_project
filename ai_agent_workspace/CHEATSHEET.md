# ALP with Enhanced Vision - Quick Cheat Sheet

## 30-Second Setup

```bash
# 1. Install dependencies
pip install pymupdf marker-pdf langchain sentence-transformers chromadb transformers

# 2. Copy config
copy config_enhanced_vision.yaml config.yaml

# 3. Add PDF & run
mkdir -p data/new_books
copy your_doc.pdf data/new_books/
python -m src.main
```

## Essential Configuration (config.yaml)

```yaml
universal_ingestion:
  vision:
    enable_table_parsing: true
    enable_figure_descriptions: false  # Set true for academic docs
    enable_smart_chunking: true
    enable_quality_metrics: true
```

## Quick Usage

### Basic Load
```python
from src.ingest import UniversalLoader
loader = UniversalLoader(config, logger)
text = loader.load("doc.pdf", use_vision=True)
```

### Get Quality Metrics
```python
quality = loader.get_last_extraction_quality()
print(f"Confidence: {quality.confidence_score:.1%}")
print(f"Tables: {quality.tables_found}")
```

### Get Tables
```python
for table in loader.get_last_tables():
    print(table.to_text())
```

### Smart Chunking
```python
chunks = loader.vision_loader.get_semantic_chunks(text)
```

## Command Reference

| Command | Purpose |
|---------|---------|
| `python -m src.main` | Start ALP CLI |
| `python -m src.main --ingest-only` | Process documents |
| `python -m src.main --api` | Start API server |
| `python demo_enhanced_vision.py` | See features demo |
| `python test_integration_enhanced_vision.py` | Test integration |

## Configuration Presets

### General Documents (Fast)
```yaml
enable_table_parsing: true
enable_figure_descriptions: false
```

### Academic Papers (Slow)
```yaml
enable_table_parsing: true
enable_figure_descriptions: true
```

### Batch Processing (Fastest)
```yaml
enable_table_parsing: false
enable_figure_descriptions: false
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "marker-pdf not available" | `pip install marker-pdf` |
| Out of memory | Set `embedding_device: cpu` |
| Too slow | Disable `enable_figure_descriptions` |
| Low quality | Enable `force_vision_mode: true` |

## Files

- `config_enhanced_vision.yaml` - Configuration template
- `QUICK_START_GUIDE.md` - Full guide
- `demo_enhanced_vision.py` - Feature demo
- `test_integration_enhanced_vision.py` - Tests

## Support

- Full guide: `QUICK_START_GUIDE.md`
- Integration details: `INTEGRATION_COMPLETE.md`
- Enhanced features: `ENHANCED_VISION_GUIDE.py`
