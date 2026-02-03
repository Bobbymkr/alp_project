# ALP User Guide - Troubleshooting & Tips

**Version:** 1.0 MVP  
**Last Updated:** Week 7

This guide helps you solve common problems with ALP.

---

## Table of Contents

1. [Common Problems](#common-problems)
2. [Installation Issues](#installation-issues)
3. [First-Run Setup](#first-run-setup)
4. [Using ALP Effectively](#using-alp-effectively)
5. [Understanding Error Messages](#understanding-error-messages)
6. [Performance Tips](#performance-tips)

---

## Common Problems

### Problem 1: "Access Denied" Error

**What You See:**
```
✗ Authentication failed - incorrect password
```

**What It Means:**
You entered the wrong password.

**How to Fix:**
1. Try entering your password again carefully
2. Check if CAPS LOCK is on
3. Make sure you're typing the correct password
4. You have 3 attempts before the system locks for 5 minutes

**If You Forgot Your Password:**
Unfortunately, there is no way to recover a forgotten password. This is by design for security. You will need to:
1. Delete the file: `data/.password_hash`
2. Restart ALP
3. Create a new password
4. Note: You will lose access to old encrypted backups

---

### Problem 2: The AI Answers Very Slowly

**What You See:**
```
⏳ Generating answer (this may take 30-60 seconds on CPU)...
```

**What It Means:**
You are running ALP on a laptop or computer without a GPU. This is normal.

**Why It's Slow:**
- Your computer uses a CPU (not a GPU)
- ALP uses a smaller AI model (TinyLlama) on CPUs
- CPUs are not designed for AI calculations
- Each answer takes 30-60 seconds

**How to Fix:**
This is not broken! It's working correctly. You have two options:

**Option 1: Wait (Recommended)**
- Be patient. 30-60 seconds is normal.
- The answer will be correct, just slower.
- This is how ALP works on laptops.

**Option 2: Use a GPU Server**
- Run ALP on a computer with an NVIDIA GPU
- This will use the faster Llama 3 model
- Answers will take only 5-10 seconds
- Example: College computer lab, cloud server

---

### Problem 3: AI Says "I Don't Know" to Everything

**What You See:**
```
I don't know based on the provided context.
```

**What It Means:**
ALP has not learned from any books yet.

**How to Fix:**

**Step 1: Check if You Added Books**
Look in this folder:
```
alp_project/data/new_books/
```

Is it empty? If yes, you need to add PDF books.

**Step 2: Add PDF Books**
1. Copy your PDF books to `data/new_books/`
2. Make sure they are PDF files (not Word documents or images)

**Step 3: Run Ingestion**
1. Start ALP: `python main.py`
2. Enter your password
3. Select "1. Ingest New Books"
4. Wait for it to finish (this takes several minutes)

**Step 4: Try Asking Again**
1. Select "2. Chat with Knowledge Base"
2. Ask your question again

**If It Still Says "I Don't Know":**
- Your question might not be in the books you gave it
- Try asking a different question
- Make sure the books actually contain information about your topic

---

### Problem 4: "Module Not Found" Error

**What You See:**
```
ModuleNotFoundError: No module named 'chromadb'
```

**What It Means:**
The required tools are not installed, or the virtual environment is not activated.

**How to Fix:**

**Step 1: Activate Virtual Environment**

**On Windows:**
```bash
venv\Scripts\activate
```

**On Mac/Linux:**
```bash
source venv/bin/activate
```

You should see `(venv)` at the start of your command line.

**Step 2: Install Tools**
```bash
pip install -r requirements.txt
```

**Step 3: Try Again**
```bash
python main.py
```

---

### Problem 5: "No PDF Files Found"

**What You See:**
```
✗ No PDF files found in data/new_books
```

**What It Means:**
The folder `data/new_books/` is empty or contains no PDF files.

**How to Fix:**
1. Open the folder: `alp_project/data/new_books/`
2. Copy your PDF books into this folder
3. Make sure the files end with `.pdf`
4. Try running "Ingest New Books" again

**Common Mistakes:**
- Putting books in the wrong folder
- Using Word documents (.docx) instead of PDFs
- Using scanned images instead of text PDFs

---

### Problem 6: "ChromaDB Not Found"

**What You See:**
```
✗ No knowledge base found!
Please ingest documents first
```

**What It Means:**
You haven't processed any books yet, so there's nothing to search.

**How to Fix:**
1. Add PDF books to `data/new_books/`
2. Run "1. Ingest New Books" from the menu
3. Wait for processing to complete
4. Then try "2. Chat with Knowledge Base" again

---

## Installation Issues

### Issue: Python Version Too Old

**Error:**
```
Python 3.7 is not supported
```

**Fix:**
1. Install Python 3.10 or newer
2. Download from: https://www.python.org/downloads/
3. During installation, check "Add Python to PATH"
4. Restart your terminal
5. Verify: `python --version`

---

### Issue: Virtual Environment Won't Activate

**On Windows - PowerShell Error:**
```
cannot be loaded because running scripts is disabled
```

**Fix:**
Run PowerShell as Administrator and type:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try activating again:
```powershell
venv\Scripts\Activate.ps1
```

---

### Issue: Installation Takes Forever

**What's Happening:**
Installing PyTorch and other AI tools takes time (10-30 minutes).

**What to Do:**
- Be patient
- Don't close the terminal
- Make sure you have a stable internet connection
- If it fails, try again: `pip install -r requirements.txt`

---

## First-Run Setup

### Creating Your First Password

**Requirements:**
- At least 8 characters
- Use a mix of letters and numbers
- Don't use common passwords like "password123"

**Good Examples:**
- `MySecretALP2024`
- `BookReader!42`
- `Learning@Home99`

**Bad Examples:**
- `12345678` (too simple)
- `password` (too common)
- `abc` (too short)

**Important:**
- Write down your password somewhere safe
- You cannot recover it if you forget
- Don't share it with anyone

---

### Adding Your First Book

**Step 1: Find a PDF Book**
- Make sure it's a real PDF (not a scanned image)
- Text should be selectable (you can copy/paste text)

**Step 2: Copy to Folder**
```
alp_project/data/new_books/your_book.pdf
```

**Step 3: Process the Book**
1. Run ALP: `python main.py`
2. Enter password
3. Select "1. Ingest New Books"
4. Wait (5-20 minutes depending on book size)

**Step 4: Verify**
- You should see: "✓ Success! Chunks created: [number]"
- If you see errors, check the logs: `logs/alp.log`

---

## Using ALP Effectively

### How to Ask Good Questions

**Good Questions (Specific):**
- "What is the definition of photosynthesis?"
- "Explain the main argument in chapter 3"
- "What are the three types of machine learning?"

**Bad Questions (Too Vague):**
- "Tell me everything"
- "What's in the book?"
- "Explain AI" (if your book doesn't cover AI)

### Understanding Citations

When ALP answers, it shows sources:

```
SOURCES:
1. introduction_to_biology.pdf (Page 42) - Relevance: 95.2%
2. biology_textbook.pdf (Page 156) - Relevance: 87.3%
```

**What This Means:**
- ALP found the answer on page 42 of your biology book
- It's 95.2% confident this is relevant
- You can check the original book to verify

### When ALP Says "I Don't Know"

This is a **good thing**! It means:
- ALP is being honest
- It didn't find the answer in your books
- It's not making up information (no hallucination)

**What to Do:**
1. Try rephrasing your question
2. Check if your books actually cover this topic
3. Add more books about the topic
4. Accept that ALP only knows what you taught it

### Using CLARA Deep Mode (Long Documents)

If your books are very long (10–50+ pages) or you ask complex, cross-book questions, ALP can use **CLARA** to extend its effective context window.

**How it works (when enabled in `config.yaml`):**
- Short, simple questions use the standard knowledge base (fast).
- Long or complex questions may use a "deep" collection of compressed memory tokens.
- You don't need to change how you ask; routing is automatic.

**What you might notice:**
- First complex query after startup may be slower while CLARA loads.
- On laptops (CPU-only), deep mode can take noticeably longer than simple questions.

If you prefer the original behavior only, your developer can set `clara.enabled: false` in `config.yaml`.

---

## Web Interface (Enhanced Frontend)

ALP includes a modern web interface that makes document management and chatting easier.

### Starting the Web Interface

```bash
cd frontend
python serve.py
```

This will:
- Start a development server on port 3000
- Automatically open your browser
- Enable hot reload (refreshes when files change)

### Accessing the Interface

**Enhanced Dashboard** (Recommended):
- URL: `http://localhost:3000/index_enhanced.html`
- Features: Document manager, upload, chat, archive view

**Original Interface** (Legacy):
- URL: `http://localhost:3000/index.html`
- Features: Basic chat only

### Using the Enhanced Dashboard

**1. Document Manager:**
- See counts of new, processed, and failed documents
- Drag and drop PDF files to upload
- Click "Process Documents" to start ingestion
- Watch real-time progress and quality metrics

**2. Chat Interface:**
- Type questions in the chat box
- Press Ctrl+Enter or click "Ask"
- View answers with source citations
- See full conversation history

**3. Archive Management:**
- Switch between "Processed" and "Failed" tabs
- View all archived documents
- Restore failed documents if needed

**4. API Configuration:**
- Change the backend URL if needed
- Settings are saved automatically
- Connection status shows if API is online

### Connecting to Remote Server

If the backend is running on a different computer:

1. Find the server IP address:
   - Linux/Mac: `ip addr show` or `ifconfig`
   - Windows: `ipconfig`

2. In the web interface, scroll to "API Configuration"

3. Enter the server URL:
   ```
   http://SERVER_IP:8000
   ```
   (Example: `http://192.168.1.100:8000`)

4. Click "Update Connection"

### Troubleshooting Web Interface

**"API Offline" Status:**
- Check backend is running: `python -m src.main --api`
- Verify the API URL is correct
- Check firewall settings
- Try `http://127.0.0.1:8000` instead of `localhost`

**"Loading..." Never Stops:**
- Check server logs for errors
- Large documents take 30-60 seconds on CPU
- Verify ChromaDB has documents

**Upload Fails:**
- Only PDF files are supported
- Maximum file size typically 100MB
- Ensure `data/new_books/` directory exists

**Browser Compatibility:**
- Chrome 80+, Firefox 75+, Safari 13+, Edge 80+
- JavaScript must be enabled
- localStorage must be enabled for settings

---

## Understanding Error Messages

### "PDF file is corrupted"

**Meaning:** The PDF file is damaged or unreadable.

**Fix:**
- Try opening the PDF in a PDF reader (Adobe, etc.)
- If it doesn't open, the file is broken
- Get a new copy of the PDF

---

### "PDF is password-protected"

**Meaning:** The PDF has a password and ALP cannot read it.

**Fix:**
1. Open the PDF in Adobe Reader
2. Enter the password
3. Save a new copy without password protection
4. Use the new copy with ALP

---

### "No text extracted (may be image-only)"

**Meaning:** The PDF is made of scanned images, not text.

**Fix:**
- This type of PDF won't work with ALP
- You need a PDF with selectable text
- Test: Can you select and copy text from the PDF?
- If no, it's an image-based PDF

---

## Performance Tips

### Making ALP Faster

**On Laptop (CPU):**
- Accept that it will be slow (30-60 seconds per answer)
- Close other programs to free up memory
- Don't run multiple questions at once
- Be patient

**On Server (GPU):**
- ALP will automatically use the GPU if available
- Answers will be much faster (5-10 seconds)
- No special setup needed

### Reducing Memory Usage

**If ALP Crashes with "Out of Memory":**

1. Process fewer books at once
2. Close other programs
3. Restart your computer
4. Process books one at a time

### Keeping ALP Healthy

**Regular Maintenance:**
1. Create backups monthly (Menu option 4)
2. Check logs occasionally: `logs/alp.log`
3. Delete old backups if disk space is low
4. Keep only books you actually use

---

## Advanced Troubleshooting

### Checking Logs

**Main Log:**
```bash
cat logs/alp.log
```
or open in a text editor

**What to Look For:**
- ERROR messages (red flags)
- WARNING messages (yellow flags)
- Recent activity

### Resetting ALP

**If Everything is Broken:**

1. **Backup your data first!**
2. Delete these folders:
   - `data/chroma_db/`
   - `data/.password_hash`
3. Keep your books in `data/new_books/`
4. Restart ALP
5. Create a new password
6. Re-ingest your books

**Warning:** This deletes all learned knowledge. Only do this as a last resort.

---

## Getting More Help

### Before Asking for Help

1. Read this guide completely
2. Check `logs/alp.log` for errors
3. Try the suggested fixes
4. Make sure you followed installation steps exactly

### Information to Provide

When asking for help, include:
- What you were trying to do
- What error message you saw
- Your Python version: `python --version`
- Your operating system (Windows/Mac/Linux)
- Contents of `logs/alp.log` (last 20 lines)

---

## Summary

**Most Common Issues:**
1. Wrong password → Try again carefully
2. Slow answers → Normal on laptops, be patient
3. "I don't know" → Add books and run ingestion
4. Module errors → Activate virtual environment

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

**"Patience and good books make ALP work well."**
