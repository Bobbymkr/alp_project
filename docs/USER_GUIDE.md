# ALP User Guide

**Version:** 4.0.0  
**Last Updated:** February 2026

This guide helps you set up and use ALP (Autonomous Learning Partner) from scratch.

---

## Table of Contents

1. [What is ALP?](#what-is-alp)
2. [Quick Start](#quick-start)
3. [First Run Setup](#first-run-setup)
4. [Adding Documents](#adding-documents)
5. [Asking Questions](#asking-questions)
6. [Settings Management](#settings-management)
7. [Main Menu Options](#main-menu-options)
8. [Advanced Features](#advanced-features)
9. [Troubleshooting](#troubleshooting)

---

## What is ALP?

ALP is a private AI assistant that reads your documents and answers questions about them.

**Key Features:**
- Works offline (no internet needed after setup)
- Keeps your data private on your computer
- Shows you where answers come from (citations)
- Handles PDFs, YouTube videos, and audio files

**How it Works:**
1. You add PDF documents to ALP
2. ALP reads and remembers the content
3. You ask questions
4. ALP finds relevant information and answers

---

## Quick Start

### Step 1: Install Python

Make sure you have Python 3.10 or newer.

**Check your version:**
```bash
python --version
```

You should see `Python 3.10.x` or higher.

### Step 2: Download ALP

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
```

### Step 3: Create Virtual Environment

This keeps ALP separate from other Python projects.

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your command line.

**Note for Windows PowerShell Users:**
If you see an error about running scripts, run this command first:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 4: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This may take 10-20 minutes. This is normal.

### Step 5: Run ALP

```bash
python main.py
```

You will see the ALP banner and a prompt to create a password.

### Step 6: Add Your First Document

1. Open the folder `data/new_books/`
2. Copy a PDF file into this folder
3. In ALP, select option `1` (Ingest New Books)
4. Wait for processing to complete

### Step 7: Ask Your First Question

1. Select option `2` (Chat with Knowledge Base)
2. Type your question about the document
3. Press Enter
4. Read the answer with source citations

---

## First Run Setup

### Creating Your Password

When you run ALP for the first time, you need to create a master password.

**Password Requirements:**
- At least 8 characters
- At least one uppercase letter (A-Z)
- At least one lowercase letter (a-z)
- At least one number (0-9)

**Good Examples:**
- `MySecret2024`
- `AlpProject123`
- `LearningPartner1`

**Important:** Write down your password. If you forget it, you cannot recover it.

### Directory Structure

ALP creates these folders automatically:

```
Learning_Partner/
├── data/
│   ├── chroma_db/        # Where ALP stores knowledge
│   ├── new_books/        # Put your PDFs here
│   └── backups/          # Backup files
├── logs/
│   └── alp.log          # Log files
├── config.yaml          # Settings file
└── main.py              # Main program
```

---

## Adding Documents

### Supported File Types

| Type | Extensions | Notes |
|------|------------|-------|
| PDF | .pdf | Text-based PDFs work best |
| YouTube | URLs | Downloads and transcribes |
| Audio | .mp3, .wav, .m4a | Transcribes with Whisper |
| Video | .mp4, .avi, .mov | Extracts audio and transcribes |

### How to Add Documents

**Method 1: Copy PDFs to Folder**

1. Copy your PDF files to `data/new_books/`
2. Run `python main.py`
3. Select option `1` (Ingest New Books)
4. Wait for processing to finish

**Method 2: YouTube Videos**

1. Run `python main.py`
2. Select option `1` (Ingest New Books)
3. Choose YouTube option
4. Paste the YouTube URL
5. Wait for download and transcription

**Processing Time:**
- Small PDF (10 pages): 30 seconds
- Medium PDF (100 pages): 2-3 minutes
- Large PDF (500 pages): 10-15 minutes

### Tips for Best Results

**Good PDFs:**
- Text you can select and copy
- Clear fonts
- Single column layout

**Problematic PDFs:**
- Scanned images without OCR
- Password-protected files
- Corrupted files

If your PDF is a scanned image, use OCR software first:
```bash
ocrmypdf input.pdf output.pdf
```

---

## Asking Questions

### Starting a Chat Session

1. Run `python main.py`
2. Select option `2` (Chat with Knowledge Base)
3. Type your question
4. Press Enter

### How to Ask Good Questions

**Good Questions:**
- "What is photosynthesis according to the biology textbook?"
- "What are the three types of machine learning?"
- "Explain the main argument in Chapter 3"

**Poor Questions:**
- "Tell me everything"
- "What's in the book?"
- "Explain AI" (too broad)

### Understanding the Answer

ALP provides:

1. **Answer** - The response to your question
2. **Sources** - Where the answer came from
3. **Relevance** - How confident ALP is

Example:
```
ANSWER:
Photosynthesis is the process plants use to convert
sunlight into energy.

SOURCES:
1. biology_textbook.pdf (Page 42) - Relevance: 95%
2. plant_science.pdf (Page 15) - Relevance: 87%
```

### When ALP Says "I Don't Know"

This is normal. It means:
- ALP did not find the answer in your documents
- ALP is being honest, not making up information
- Your question may not be covered by your documents

**What to do:**
1. Rephrase your question
2. Add more documents about the topic
3. Check if your documents cover this topic

---

## Settings Management

ALP stores all settings in the `config.yaml` file. You can edit this file directly to change how ALP works.

### How to Edit Settings

1. Open `config.yaml` in any text editor
2. Find the setting you want to change
3. Edit the value
4. Save the file
5. Restart ALP for changes to take effect

### Common Settings to Change

**Change the AI Model:**

```yaml
model:
  llm_model_name: "meta-llama/Meta-Llama-3-8B-Instruct"
  llm_temperature: 0.1
  llm_max_tokens: 512
```

- `llm_model_name`: Which AI model to use
- `llm_temperature`: Creativity level (0.0 = strict, 1.0 = creative)
- `llm_max_tokens`: Maximum answer length

**Change Text Processing:**

```yaml
text_processing:
  chunk_size: 500
  chunk_overlap: 50
```

- `chunk_size`: How much text to process at once (larger = more context)
- `chunk_overlap`: How much text chunks overlap (helps maintain context)

**Change Retrieval Settings:**

```yaml
rag:
  retrieval_top_k: 5
  similarity_threshold: 0.7
```

- `retrieval_top_k`: Number of document chunks to retrieve
- `similarity_threshold`: Minimum similarity score (0.0 to 1.0)

**Enable GPU Acceleration:**

```yaml
model:
  embedding_device: "cuda"  # Use "cpu" if no GPU
```

**Change Logging Level:**

```yaml
logging:
  log_level: "INFO"  # Options: DEBUG, INFO, WARNING, ERROR
```

### Settings Categories

| Category | Purpose |
|----------|---------|
| `model` | AI model configuration |
| `rag` | Retrieval and search settings |
| `text_processing` | How documents are split |
| `security` | Password and authentication |
| `paths` | File and folder locations |
| `logging` | Log file settings |
| `backup` | Backup configuration |
| `performance` | Speed and memory settings |

### Testing Your Changes

After changing settings:

1. Save `config.yaml`
2. Restart ALP: `python main.py`
3. Select option `6` (Settings) to verify changes
4. Test with a question to see if behavior changed

### Common Configuration Changes

**Make ALP Faster (Lower Quality):**

```yaml
rag:
  retrieval_top_k: 3
model:
  llm_max_tokens: 256
```

**Make ALP More Accurate (Slower):**

```yaml
rag:
  retrieval_top_k: 10
text_processing:
  chunk_size: 1000
model:
  llm_max_tokens: 1024
```

**Reduce Memory Usage:**

```yaml
performance:
  batch_size: 16
  max_workers: 2
text_processing:
  chunk_size: 300
```

---

## Main Menu Options

When you run ALP, you see these options:

| Option | Name | What it Does |
|--------|------|--------------|
| 1 | Ingest New Books | Process new documents |
| 2 | Chat with Knowledge Base | Ask questions |
| 3 | Run Consistency Check | Verify data integrity |
| 4 | Create Backup | Backup your knowledge base |
| 5 | Show Dashboard | View system statistics |
| 6 | Settings | Display current settings |
| 7 | Manual Auto-Pilot Test | Test automated features |
| 8 | Performance Tuning | Optimize speed and accuracy |
| 9 | Multi-Perspective Chat | Get balanced analysis |
| 10 | Domain Management | Manage knowledge domains |
| 11 | View Conflicts | See detected conflicts |
| 0 | Exit | Close ALP |

### Option Details

**Option 1: Ingest New Books**

Processes documents in `data/new_books/`. ALP:
1. Scans for new files
2. Extracts text
3. Creates searchable chunks
4. Stores in the knowledge base

**Option 2: Chat with Knowledge Base**

Interactive question-answer session. Commands:
- Type your question and press Enter
- Type `exit` or `quit` to return to menu
- Type `help` for tips

**Option 4: Create Backup**

Creates an encrypted backup of your knowledge base. You need to provide a backup password.

**Option 5: Show Dashboard**

Shows:
- Documents ingested
- Total chunks created
- Storage used
- System status

**Option 8: Performance Tuning**

Helps you find the best settings for your hardware. Runs tests to optimize:
- Chunk size
- Maximum tokens
- Retrieval speed

**Option 9: Multi-Perspective Chat**

Provides balanced analysis with:
- Multiple viewpoints (pro/con/neutral)
- Detected conflicts between sources
- Confidence scores

**Option 10: Domain Management**

Manage specialized knowledge areas. Domains help organize documents by topic.

---

## Advanced Features

These features are for advanced users.

### Vision Processing for Scanned PDFs

If your PDFs are scanned images, ALP can use vision processing to read them.

**Enable in config.yaml:**

```yaml
universal_ingestion:
  vision:
    enabled: true
    loader: "mineru"  # Options: mineru, deepseek, marker
```

**Available Vision Loaders:**

| Loader | Speed | Accuracy | Best For |
|--------|-------|----------|----------|
| mineru | Medium | High | Complex layouts |
| deepseek | Fast | Medium | Simple documents |
| marker | Slow | Highest | High-quality output |

**Note:** Vision processing requires additional dependencies and is slower than text processing.

### Multi-Perspective Analysis

Get balanced answers showing different viewpoints.

**Enable in config.yaml:**

```yaml
perspectives:
  enabled: true
```

**Usage:**
1. Select option `9` (Multi-Perspective Chat)
2. Ask your question
3. ALP shows pro/con/neutral perspectives
4. Conflicts between sources are highlighted

### Domain-Specific Learning

Organize documents into domains for specialized knowledge.

**Usage:**
1. Select option `10` (Domain Management)
2. Create a new domain
3. Add sources to the domain
4. Use domain-specific queries in chat

---

## Troubleshooting

### Problem: "Access Denied" Error

**What You See:**
```
Authentication failed - incorrect password
```

**Solution:**
1. Check if CAPS LOCK is on
2. Type your password carefully
3. You have 3 attempts before a 5-minute lockout

**If You Forgot Your Password:**
1. Delete the file: `data/.password_hash`
2. Restart ALP
3. Create a new password
4. Note: You will lose access to old encrypted backups

### Problem: AI Answers Very Slowly

**What You See:**
```
Generating answer (this may take 30-60 seconds on CPU)...
```

**Cause:** You are running ALP on a CPU (no GPU).

**Solutions:**
1. Be patient - 30-60 seconds is normal on CPU
2. Use a computer with an NVIDIA GPU for faster responses
3. Reduce settings for faster but shorter answers

**Make it Faster:**

Edit `config.yaml`:
```yaml
rag:
  retrieval_top_k: 3
model:
  llm_max_tokens: 256
```

### Problem: AI Says "I Don't Know" to Everything

**Cause:** No documents have been processed.

**Solution:**
1. Check if you added PDFs to `data/new_books/`
2. Run option `1` (Ingest New Books)
3. Wait for processing to complete
4. Try asking again

**If Still Not Working:**
- Your question may not be in your documents
- Try rephrasing your question
- Add more relevant documents

### Problem: "Module Not Found" Error

**What You See:**
```
ModuleNotFoundError: No module named 'chromadb'
```

**Solution:**

1. Make sure virtual environment is activated:
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`
   
2. You should see `(venv)` in your terminal

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Problem: "No PDF Files Found"

**What You See:**
```
No PDF files found in data/new_books
```

**Solution:**
1. Check the folder `data/new_books/`
2. Make sure files end with `.pdf`
3. Make sure files are not in a subfolder

### Problem: "ChromaDB Not Found"

**What You See:**
```
No knowledge base found!
Please ingest documents first
```

**Solution:**
1. Add PDFs to `data/new_books/`
2. Run option `1` (Ingest New Books)
3. Wait for processing

### Problem: Installation Takes Too Long

**What's Happening:**
Installing PyTorch and AI models takes 10-30 minutes.

**What to Do:**
- Wait patiently
- Do not close the terminal
- Ensure stable internet connection
- If it fails, try again

### Problem: Out of Memory

**What You See:**
- System freezes
- "Memory Error" message
- Process killed

**Solution:**

Edit `config.yaml`:
```yaml
performance:
  batch_size: 8
  max_workers: 2
text_processing:
  chunk_size: 300
```

Also:
- Close other programs
- Process fewer files at once
- Add more RAM if possible

### Problem: Virtual Environment Won't Activate (Windows)

**Error:**
```
cannot be loaded because running scripts is disabled
```

**Solution:**

Run PowerShell as Administrator:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try again:
```powershell
venv\Scripts\Activate.ps1
```

---

## Getting More Help

### Before Asking for Help

1. Read this guide completely
2. Check `logs/alp.log` for errors
3. Try the suggested fixes above

### Information to Provide

When asking for help, include:
- What you were trying to do
- What error message you saw
- Your Python version: `python --version`
- Your operating system
- Last 20 lines of `logs/alp.log`

---

## Summary

**Most Common Issues:**
1. Wrong password - Try again carefully
2. Slow answers - Normal on CPU, be patient
3. "I don't know" - Add documents and run ingestion
4. Module errors - Activate virtual environment

**Remember:**
- ALP only knows what you teach it
- Slow on laptops is normal
- "I don't know" is better than wrong answers
- Check logs when something goes wrong

**Need More Help?**
- Check `README.md` for installation steps
- Look at `logs/alp.log` for error details
- Make sure Python 3.10+ is installed
- Verify virtual environment is activated

---

**"Good documents and patience make ALP work well."**
