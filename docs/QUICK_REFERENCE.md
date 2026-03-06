# Quick Reference Card

Essential commands for daily ALP use.

## Installation

```bash
git clone https://github.com/your-org/alp.git
cd alp
pip install -r requirements.txt
python main.py
```

## CLI Commands

| Command | Action |
|---------|--------|
| `python main.py` | Start ALP CLI |
| `python api/app.py` | Start API server |
| `python main.py --version` | Show version |

## Menu Options

1. **Ingest New Books** - Process PDFs
2. **Ingest Course (YouTube/Coursera/ZIP)** - *(NEW)* Download and ingest video courses
3. **Chat with Knowledge Base** - Ask questions
4. **Run Consistency Check** - Verify data
5. **Create Backup** - Protect data
6. **Show Dashboard** - View status
7. **Settings** - View config
8. **Auto-Pilot Test** - Test AI
9. **Performance Tuning** - Optimize
10. **Exit** - Quit ALP

## Course Ingestion *(NEW)*

```bash
# Run directly via test script
python scripts/test_course_ingest.py --url <youtube-url> --name "My Course"
```

```bash
# API call
curl -X POST http://localhost:8000/ingest_course \
  -H "X-API-Key: key" \
  -H "Content-Type: application/json" \
  -d '{"source_type":"youtube","url":"https://youtu.be/...","course_name":"My Course"}'
```

**Supported sources:**

- `youtube` — playlist or single video URL
- `coursera` — course slug + `cookies_path` to `cookies.txt`
- `zip` — absolute path to a local `.zip` archive of videos

## Document Ingestion

```bash
# Copy PDFs to folder
cp *.pdf data/new_books/

# Run ingestion
python main.py
# Select option 1
```

## API Quick Calls

```bash
# Health check
curl http://localhost:8000/health

# Chat
curl -X POST http://localhost:8000/chat \
  -H "X-API-Key: key" \
  -d '{"question":"What is AI?"}'

# Upload PDF
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: key" \
  -F "file=@doc.pdf"
```

## Common File Locations

| File/Dir | Path |
|----------|------|
| Config | `config.yaml` |
| Data | `data/` |
| Logs | `logs/alp.log` |
| New PDFs | `data/new_books/` |
| Database | `data/chroma_db/` |
| Backups | `data/backups/` |

## Troubleshooting Quick Fixes

| Problem | Solution |
|---------|----------|
| Install fails | `pip install --upgrade pip` |
| Out of memory | Use CPU: `embedding_device: "cpu"` |
| API won't connect | Check port: `lsof -i :8000` |
| Slow responses | Reduce `chunk_size` to 300 |
| Forgot password | Delete `data/.password_hash` |

## Configuration Snippets

**Enable GPU:**

```yaml
model:
  embedding_device: "cuda"
```

**Reduce memory:**

```yaml
text_processing:
  chunk_size: 300
rag:
  retrieval_top_k: 3
```

**Change API key:**

```yaml
api:
  api_key: "sk-alp-your-new-key"
```

## Docker Commands

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Logs
docker-compose logs -f

# Update
docker-compose pull && docker-compose up -d
```

## Log Commands

```bash
# View logs
tail -f logs/alp.log

# Search errors
grep "ERROR" logs/alp.log

# Last 100 lines
tail -100 logs/alp.log
```

## Keyboard Shortcuts

- `Ctrl+C` - Cancel operation
- `Enter` - Confirm selection
- `↑/↓` - Navigate history

## Emergency Commands

```bash
# Reset password
rm data/.password_hash

# Clear database (DANGER!)
rm -rf data/chroma_db/*

# Full reset (DANGER!)
rm -rf data/ logs/
```

## Support

- Documentation: `docs/`
- Issues: GitHub Issues
- Logs: `logs/alp.log`
