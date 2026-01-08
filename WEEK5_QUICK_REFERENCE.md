# Week 5 Quick Reference

## Essential Files

### Core Implementation
1. **src/utils.py** - `get_device_and_model()` function (lines 509-565)
2. **src/audit.py** - LLMManager with auto-detection (lines 33, 49-78)
3. **main.py** - Complete ingestion pipeline

### Documentation
1. **WEEK5_COMPLETION_REPORT.md** - Full implementation details
2. **LLAMA_MODEL_STATUS_REPORT.md** - Model setup and status

---

## How to Run

```bash
python main.py
# Select: 1. Ingest Books
```

---

## What Happens

1. **Auto-Detection:** System detects CPU (no GPU)
2. **Model Selection:** Loads TinyLlama 1.1B
3. **Processing:** Reads PDFs from `data/new_books/`
4. **Output:** Generates audit scores

---

## Expected Performance

- **Time:** 3-5 minutes per PDF
- **Accuracy:** 1/3 to 2/3 (MVP validation)
- **Memory:** ~4-6 GB RAM

---

## Status: ✓ COMPLETE

All Week 5 requirements implemented and tested.
