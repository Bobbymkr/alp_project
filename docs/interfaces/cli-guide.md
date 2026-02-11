# CLI Complete Guide

Complete reference for ALP's Command-Line Interface.

## Starting ALP

```bash
# Basic start
python main.py

# With password (non-interactive)
python main.py --password yourpassword

# Rotate logs
python main.py --rotate-logs

# Show version
python main.py --version
```

## Main Menu Options

### Option 1: Ingest New Books
Process PDFs and other documents.

**What it does:**
- Scans `data/new_books/` for PDF files
- Extracts text from each page
- Creates searchable chunks
- Stores in ChromaDB

**Usage:**
```
Select option: 1

📥 Ingest New Books
═══════════════════════════════════════════════════════════════

Found 3 PDF file(s) in data/new_books/

Processing: book1.pdf
  Page 5/120 ████████████████████ 100%
  Created 450 chunks

Processing: book2.pdf
  Page 1/85  ████████████████████ 100%
  Created 320 chunks

✓ Successfully processed 3 files
  Total chunks created: 870

Press Enter to continue...
```

**Pre-processing:**
1. Copy PDFs to `data/new_books/`
2. Run ingestion
3. Wait for completion
4. Processed PDFs stay in folder (for reference)

**Supported Formats:**
- PDF (text-based, not scanned images)
- YouTube URLs (converted to text)
- Audio files (mp3, wav, transcribed)
- Video files (mp4, transcribed)

### Option 2: Chat with Knowledge Base
Ask questions about your documents.

**What it does:**
- Searches vector database for relevant chunks
- Builds context from top matches
- Generates answer using LLM
- Shows source citations

**Usage:**
```
Select option: 2

💬 Chat with Knowledge Base
═══════════════════════════════════════════════════════════════

Your question: What is machine learning?

🤖 ALP: Machine learning is a subset of artificial intelligence
that enables computers to learn and improve from experience
without being explicitly programmed. According to your
documents, it involves algorithms that can identify patterns
in data and make predictions.

📚 Sources:
  1. ai_textbook.pdf (Page 42) - Relevance: 95%
  2. intro_ml.pdf (Page 15) - Relevance: 88%
  3. ai_textbook.pdf (Page 44) - Relevance: 85%

Your question: [type 'exit' to quit or ask another]
> How does supervised learning work?

🤖 ALP: Supervised learning is a type of machine learning where
the algorithm learns from labeled training data...

Your question: [type 'exit' to quit or ask another]
> exit

Returning to main menu...
```

**Tips:**
- Be specific in your questions
- Use follow-up questions for context
- Check citations to verify sources
- Type 'exit' to return to menu

### Option 3: Run Consistency Check
Verify data integrity and detect issues.

**What it does:**
- Checks for orphaned chunks
- Verifies document hashes
- Tests retrieval quality
- Reports statistics

**Usage:**
```
Select option: 3

🔍 Running Consistency Check
═══════════════════════════════════════════════════════════════

Checking document integrity...
  ✓ 150 documents indexed
  ✓ 45,000 chunks verified
  ⚠ 2 documents need re-processing

Checking retrieval system...
  ✓ Vector database accessible
  ✓ Embedding model loaded
  ✓ Average retrieval time: 0.45s

Audit Results:
  Status: HEALTHY
  Issues found: 2 (minor)
  Recommendation: Re-process documents marked for review

Press Enter to continue...
```

**When to run:**
- After bulk ingestion
- Weekly maintenance
- Before important backups
- If search results seem wrong

### Option 4: Create Backup
Protect your knowledge base with encrypted backups.

**What it does:**
- Compresses ChromaDB
- Encrypts with password
- Saves to backup location
- Includes metadata

**Usage:**
```
Select option: 4

💾 Create Backup
═══════════════════════════════════════════════════════════════

Enter backup password: ********
Confirm password: ********

Backup location [./backups]: 

Creating backup...
  Compressing database... Done
  Encrypting archive... Done
  
✓ Backup created successfully
  Location: ./backups/alp_backup_20260112_143022.zip
  Size: 2.4 GB
  Files: 150 documents, 45,000 chunks

Press Enter to continue...
```

**Restore from backup:**
See [Backup & Restore](../workflows/backup-restore.md)

### Option 5: Show Dashboard
View system status and metrics.

**What it shows:**
- Document count
- Total chunks
- Storage usage
- Recent activity
- System health

**Usage:**
```
Select option: 5

📊 System Dashboard
═══════════════════════════════════════════════════════════════

📚 Documents:
  Total ingested: 150
  Last ingestion: 2026-01-12 14:30
  Processing queue: 0

💾 Storage:
  Database size: 4.2 GB
  Chunks: 45,000
  Backups: 3 (12.6 GB)

⚡ Performance:
  Avg ingestion time: 45s per document
  Avg query time: 2.3s
  Cache hit rate: 78%

🔒 Security:
  Authentication: Enabled
  Last backup: 2026-01-11 08:00
  
✓ System Status: HEALTHY

Press Enter to continue...
```

### Option 6: Settings
View current configuration (read-only).

**What it shows:**
- Model configuration
- Security settings
- Performance settings
- Feature flags

**Usage:**
```
Select option: 6

⚙️  Settings (View Only)
═══════════════════════════════════════════════════════════════

Model Configuration:
  LLM Model: meta-llama/Meta-Llama-3-8B-Instruct
  Temperature: 0.1
  Max Tokens: 512
  Embedding Model: sentence-transformers/all-MiniLM-L6-v2

Security:
  Authentication: Enabled
  Max Login Attempts: 3
  Lockout Duration: 300s

Performance:
  Batch Size: 32
  Max Workers: 4
  Chunk Size: 500

Features:
  Vision: Enabled
  Audio: Enabled
  CLARA: Enabled

To modify settings, edit config.yaml

Press Enter to continue...
```

**Note:** Settings are view-only in CLI. Edit `config.yaml` directly to change.

### Option 7: Manual Auto-Pilot Test
Test AI features manually.

**What it does:**
- Tests LLM connectivity
- Checks model responses
- Validates pipeline

**Usage:**
```
Select option: 7

🤖 Manual Auto-Pilot Test
═══════════════════════════════════════════════════════════════

Testing LLM connectivity...
  ✓ Model loaded: Llama-3-8B
  ✓ Response time: 1.2s
  ✓ Token generation: Working

Test question: "What is 2+2?"
Response: "2+2 equals 4"
  ✓ Logic: Correct
  ✓ Format: Valid

✓ All tests passed!

Press Enter to continue...
```

### Option 8: Performance Tuning
Optimize ALP for your hardware.

**What it does:**
- Benchmarks current performance
- Tests different configurations
- Recommends optimizations
- Applies settings

**Usage:**
```
Select option: 8

⚡ Performance Tuning
═══════════════════════════════════════════════════════════════

Current Configuration:
  Batch Size: 32
  Max Workers: 4
  Device: CPU

Running benchmarks...
  Test 1/5: Document ingestion ████████░░ 80%
  
Results:
  Current ingestion rate: 45s per document
  Recommended batch size: 16 (for your 8GB RAM)
  
Apply recommended settings? (y/n): y

✓ Settings optimized!
  Batch size: 16 → 32
  Workers: 4 → 2
  
Expected improvement: 25% faster ingestion

Press Enter to continue...
```

### Option 9: Exit
Quit ALP and return to shell.

**Usage:**
```
Select option: 9

🚪 Exiting ALP...

Saving session state... Done
Closing connections... Done

Goodbye! 👋
```

## Keyboard Shortcuts

While in CLI:
- `Enter` - Confirm selection
- `Ctrl+C` - Cancel current operation
- `↑` / `↓` - Navigate history (in some terminals)
- `Tab` - Auto-complete (limited)

## Tips & Tricks

### 1. Keep Terminal Open
Don't close the terminal while processing - operations run in foreground.

### 2. Check Logs
If something goes wrong:
```bash
tail -f logs/alp.log
```

### 3. Use Another Terminal
Keep ALP running in one terminal, add files from another:
```bash
# Terminal 1: Running ALP
python main.py

# Terminal 2: Add files
cp ~/Downloads/*.pdf alp-project/data/new_books/
```

### 4. Batch Operations
For batch processing, use [CLI Scripting](cli-scripting.md).

### 5. Regular Backups
Create backups weekly:
```bash
# Add to crontab for automatic weekly backups
0 2 * * 0 cd /path/to/alp && echo "4" | python main.py
```

## Common Workflows

### Workflow 1: Daily Use
```
1. python main.py
2. Option 1: Ingest any new PDFs
3. Option 2: Chat and ask questions
4. Option 9: Exit
```

### Workflow 2: Weekly Maintenance
```
1. python main.py
2. Option 3: Run consistency check
3. Option 4: Create backup
4. Option 5: Check dashboard
5. Option 9: Exit
```

### Workflow 3: Adding Large Collection
```
1. Copy all PDFs to data/new_books/
2. python main.py
3. Option 1: Ingest (may take hours for 100+ files)
4. Option 3: Run consistency check
5. Option 4: Create backup
6. Option 9: Exit
```

## Troubleshooting CLI

### Problem: "Permission denied"
**Solution:**
```bash
chmod +x main.py
# or run with: python main.py
```

### Problem: "Module not found"
**Solution:**
```bash
# Make sure you're in project root
pwd  # Should show alp-project

# Activate virtual environment
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate  # Windows
```

### Problem: "Port already in use" (if API starts)
**Solution:**
```bash
# Find and kill process
lsof -i :8000
kill -9 <PID>
```

### Problem: Menu not responding
**Solution:**
- Press Enter after typing number
- Check if ALP is still running: `ps aux | grep main.py`
- Restart if frozen: `Ctrl+C` then `python main.py`

## Next Steps

👉 [CLI Scripting](cli-scripting.md) - Automate with scripts
👉 [Document Ingestion](../workflows/ingestion.md) - Master document processing
👉 [Chat & Q&A](../workflows/chat.md) - Advanced querying techniques
