# Document Ingestion Guide

Complete guide to adding documents to ALP.

## Supported Document Types

| Type | Extensions | Method | Notes |
|------|------------|--------|-------|
| **PDF** | .pdf | CLI/API/Web | Text-based PDFs work best |
| **YouTube** | URLs | CLI/API/Web | Auto-downloads and transcribes |
| **Audio** | .mp3, .wav, .m4a | API/Web | Transcribed with Whisper |
| **Video** | .mp4, .avi, .mov | API/Web | Audio extracted and transcribed |
| **Code** | .py, .js, .java | API | Docstrings/comments extracted |

## Method 1: CLI (Recommended)

### Ingest PDFs

```bash
# Step 1: Copy PDFs to folder
cp ~/Downloads/*.pdf data/new_books/

# Step 2: Run ALP
python main.py

# Step 3: Select option 1 "Ingest New Books"
```

**What happens:**
1. ALP scans `data/new_books/` for PDFs
2. Extracts text from each page
3. Creates searchable chunks (default: 500 chars)
4. Generates embeddings
5. Stores in ChromaDB
6. Shows progress bar
7. Reports results

**Processing time:**
- Small PDF (10 pages): ~30 seconds
- Medium PDF (100 pages): ~2-3 minutes
- Large PDF (500 pages): ~10-15 minutes

### Ingest YouTube Videos

```bash
python main.py
# Select option 1
# Choose "YouTube URL"
# Enter: https://youtube.com/watch?v=VIDEO_ID
```

**What happens:**
1. Downloads audio from YouTube
2. Transcribes with Whisper
3. Segments into 5-minute blocks
4. Creates parent-child relationships
5. Stores searchable text

**Processing time:**
- 10-minute video: ~2-3 minutes
- 1-hour video: ~10-15 minutes

### Batch Ingestion

For many files, use the scripting guide:

👉 [CLI Scripting](../interfaces/cli-scripting.md)

## Method 2: API

### Upload Single PDF

```bash
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: your-key" \
  -F "file=@document.pdf"
```

### Ingest from Path

```bash
curl -X POST http://localhost:8000/ingest \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/document.pdf",
    "metadata": {"category": "research"}
  }'
```

### Ingest YouTube

```bash
curl -X POST http://localhost:8000/ingest_media \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://youtube.com/watch?v=VIDEO_ID",
    "source_type": "youtube",
    "language": "en"
  }'
```

### Upload Audio

```bash
curl -X POST http://localhost:8000/ingest_media \
  -H "X-API-Key: your-key" \
  -F "file=@recording.mp3" \
  -F "source_type=audio"
```

## Method 3: Web UI

1. Open http://localhost:3000
2. Click "Ingest" tab
3. Choose method:
   - **Drag & drop** PDFs
   - **Paste YouTube URL**
   - **Upload audio/video**
4. Monitor progress
5. View completed uploads

## Preparing Documents

### PDF Best Practices

**✅ Good PDFs:**
- Text-based (not scanned images)
- Clear fonts
- Single column layout
- Page numbers visible

**❌ Avoid:**
- Scanned documents without OCR
- Heavily formatted layouts
- Password protection
- Corrupted files

**Optimize PDFs:**
```bash
# Reduce file size
gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dPDFSETTINGS=/ebook \
   -dNOPAUSE -dQUIET -dBATCH -sOutputFile=output.pdf input.pdf

# Extract text for verification
pdftotext input.pdf - | head -20
```

### YouTube Best Practices

- Use clear audio videos
- Prefer educational content
- Avoid music-only videos
- Check video length (longer = more processing time)

## Monitoring Ingestion

### View Progress

**CLI:**
```
Processing: document.pdf
  Page 45/120 █████████████████░░░  75%
```

**Logs:**
```bash
tail -f logs/alp.log
grep "ingestion" logs/alp.log
```

**API:**
```bash
curl http://localhost:8000/metrics -H "X-API-Key: your-key"
```

### Check Status

```bash
python main.py
# Select option 5 "Show Dashboard"
```

Shows:
- Documents ingested
- Total chunks created
- Storage used
- Failed files

## Post-Ingestion Verification

### Test Search

```bash
python main.py
# Select option 2 "Chat with Knowledge Base"

Your question: What is this document about?

# Should return relevant answer with citations
```

### Run Consistency Check

```bash
python main.py
# Select option 3 "Run Consistency Check"
```

Verifies:
- All chunks indexed
- No orphaned data
- Retrieval working

## Troubleshooting Ingestion

### Problem: "No text extracted"

**Cause:** PDF is scanned image without OCR

**Solutions:**
1. Use OCR tool first:
   ```bash
   ocrmypdf input.pdf output.pdf
   ```
2. Use Vision Mode (if enabled):
   ```yaml
   universal_ingestion:
     vision:
       enabled: true
       force_vision_mode: true
   ```

### Problem: "Out of memory"

**Cause:** PDF too large or too many concurrent files

**Solutions:**
1. Process in smaller batches
2. Reduce chunk size:
   ```yaml
   text_processing:
     chunk_size: 300
   ```
3. Use CPU instead of GPU
4. Add more RAM or swap space

### Problem: "Duplicate file detected"

**Cause:** File already processed (based on hash)

**Solutions:**
1. Skip existing (default behavior)
2. Force re-process:
   ```yaml
   ingestion:
     skip_existing: false
   ```

### Problem: YouTube download fails

**Cause:** Video unavailable, age-restricted, or region-blocked

**Solutions:**
1. Check video is public
2. Update yt-dlp:
   ```bash
   pip install -U yt-dlp
   ```
3. Use alternative URL format (youtu.be)

### Problem: Slow ingestion

**Optimizations:**
1. Enable GPU:
   ```yaml
   model:
     embedding_device: "cuda"
   ```
2. Increase batch size:
   ```yaml
   performance:
     batch_size: 64
   ```
3. Use SSD for data directory
4. Process during off-hours

## Batch Ingestion Strategies

### Strategy 1: Nightly Processing

```bash
#!/bin/bash
# nightly_ingest.sh

cd /path/to/alp-project

# Copy all new PDFs
cp /shared/documents/*.pdf data/new_books/

# Run ingestion
echo "1" | python main.py >> logs/nightly_ingest.log 2>&1

# Move processed files
mv data/new_books/*.pdf /shared/documents/processed/
```

Add to crontab:
```bash
0 2 * * * /path/to/nightly_ingest.sh
```

### Strategy 2: Watch Folder

```python
# watch_folder.py
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess

class PDFHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.src_path.endswith('.pdf'):
            subprocess.run(['python', 'ingest_single.py', event.src_path])

observer = Observer()
observer.schedule(PDFHandler(), path='/shared/incoming')
observer.start()
```

### Strategy 3: Priority Queue

Process important documents first:

```bash
# Priority folders
mkdir -p data/new_books/{urgent,normal,low}

# Process in order
for priority in urgent normal low; do
    cp data/new_books/$priority/*.pdf data/new_books/
    echo "1" | python main.py
    rm data/new_books/*.pdf
done
```

## Performance Benchmarks

**Typical Processing Times:**

| Document Type | Size | Time (CPU) | Time (GPU) |
|---------------|------|------------|------------|
| PDF (50 pages) | 5 MB | 2 min | 30 sec |
| PDF (200 pages) | 20 MB | 8 min | 2 min |
| YouTube (15 min) | - | 5 min | 3 min |
| YouTube (1 hour) | - | 20 min | 12 min |
| Audio (30 min) | 30 MB | 4 min | 2 min |

## Next Steps

👉 [Chat & Q&A](chat.md) - Start querying your documents
👉 [Batch Processing](batch-processing.md) - Automate large-scale ingestion
👉 [CLI Scripting](../interfaces/cli-scripting.md) - Build custom ingestion pipelines
