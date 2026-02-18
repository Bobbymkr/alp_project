# First Run Setup

This guide shows you what happens when you run ALP for the first time.

---

## What Happens on First Run

When you run ALP for the first time:

1. **Directories are created** - ALP creates the folders it needs
2. **Password is set** - You create a master password
3. **Configuration is validated** - ALP checks settings
4. **Welcome screen appears** - You see the main menu

---

## Step 1: Start ALP

```bash
python main.py
```

You will see the ALP banner:

```
============================================================
           AUTONOMOUS LEARNING PARTNER (ALP)
           Version: 4.0.0
============================================================
```

---

## Step 2: Create Master Password

If this is your first time, you will be prompted to create a password.

```
FIRST TIME SETUP
============================================================

Welcome to Autonomous Learning Partner!
Before we begin, you need to set a master password.

Password Requirements:
  - Minimum 8 characters
  - At least one uppercase letter
  - At least one lowercase letter
  - At least one digit
  - This password will protect your system
  - Keep it safe - it cannot be recovered if lost

Enter master password (Attempt 1/3): 
```

### Password Requirements

Your password must have:
- At least 8 characters
- At least one uppercase letter (A-Z)
- At least one lowercase letter (a-z)
- At least one number (0-9)

### Good Password Examples

- `MySecret2024`
- `AlpProject123`
- `LearningPartner1`

### Bad Password Examples

- `12345678` (too simple)
- `password` (too common)
- `abc` (too short)

### Important

- Write down your password somewhere safe
- You cannot recover a forgotten password
- If you forget your password, you must reset everything

---

## Step 3: Verify Directories

ALP creates this folder structure automatically:

```
Learning_Partner/
├── data/
│   ├── chroma_db/        # Knowledge base storage
│   ├── new_books/        # Put PDFs here
│   └── backups/          # Backup files
├── logs/
│   └── alp.log          # Application logs
├── config.yaml          # Settings
└── main.py              # Main program
```

You can verify these exist:

```bash
ls data/
ls logs/
```

---

## Step 4: Main Menu

After setting your password, you will see the main menu:

```
MAIN MENU
============================================================

1. Ingest New Books (Process PDFs)
2. Chat with Knowledge Base
3. Run Consistency Check (Audit)
4. Create Backup
5. Show Dashboard
6. Settings
7. Manual Auto-Pilot Test
8. Performance Tuning (Week 10)
9. Multi-Perspective Chat
10. Domain Management
11. View Conflicts
0. Exit

Enter your choice: 
```

---

## Step 5: Check Dashboard

Select option `5` to see your system status:

```
SYSTEM DASHBOARD
============================================================
Documents Ingested: 0
Total Chunks: 0
Storage Used: 0 MB
System Status: Ready
============================================================
```

This shows you have a fresh installation with no documents yet.

---

## Step 6: View Settings

Select option `6` to see your current settings:

```
CURRENT SETTINGS
============================================================

LLM Model: meta-llama/Meta-Llama-3-8B-Instruct
Embedding Model: sentence-transformers/all-MiniLM-L6-v2
Device: cpu

RAG Settings:
  - Retrieval Top K: 5
  - Strict Mode: True
  - Citations: True
```

These are the default settings. You can change them later.

---

## Customize Settings

You can change how ALP works by editing `config.yaml`.

### How to Edit Settings

1. Open `config.yaml` in any text editor
2. Find the setting you want to change
3. Edit the value
4. Save the file
5. Restart ALP for changes to take effect

### Common Settings to Customize

**Enable GPU (if you have NVIDIA GPU):**

```yaml
model:
  embedding_device: "cuda"
```

**Change Answer Length:**

```yaml
model:
  llm_max_tokens: 512  # Higher = longer answers
```

**Change How Documents Are Processed:**

```yaml
text_processing:
  chunk_size: 500      # Size of text chunks
  chunk_overlap: 50    # Overlap between chunks
```

**Change Search Settings:**

```yaml
rag:
  retrieval_top_k: 5          # Number of chunks to retrieve
  similarity_threshold: 0.7   # Minimum similarity score
```

### When to Restart ALP

You must restart ALP after changing settings:

```bash
# Exit ALP (select option 0)
# Start again
python main.py
```

---

## Quick Test

After first run, do a quick test to make sure everything works.

### Test 1: Add a Document

1. Copy a PDF file to `data/new_books/`
2. Select option `1` (Ingest New Books)
3. Wait for processing to complete

### Test 2: Ask a Question

1. Select option `2` (Chat with Knowledge Base)
2. Type a question about your document
3. Press Enter
4. Read the answer

### Test 3: Create a Backup

1. Select option `4` (Create Backup)
2. Enter a backup password
3. Backup is created in `data/backups/`

---

## First Run Checklist

Use this checklist to verify your setup:

- [ ] Python 3.10+ installed
- [ ] Virtual environment activated (`(venv)` visible)
- [ ] ALP starts without errors
- [ ] Password created successfully
- [ ] Can see main menu (options 0-11)
- [ ] Dashboard shows (option 5)
- [ ] Settings display correctly (option 6)
- [ ] Added first document (option 1)
- [ ] Asked first question (option 2)

---

## Troubleshooting First Run

### Problem: Password requirements not met

**Error:**
```
Password must be at least 8 characters
Password must contain uppercase and lowercase letters
Password must contain at least one number
```

**Solution:**
Use a stronger password. Example: `MyPassword123`

### Problem: "Config file not found"

**Solution:**
```bash
# Check if config.yaml exists
ls config.yaml

# If missing, copy from example
cp config.example.yaml config.yaml
```

### Problem: "Permission denied" when creating directories

**Solution:**

**Windows:**
Run terminal as Administrator.

**Mac/Linux:**
```bash
sudo chown -R $USER:$USER data/ logs/
```

### Problem: "Port already in use" (API mode)

**Solution:**
Find and kill the process using the port:

```bash
# Mac/Linux
lsof -i :8000
kill -9 <PID>

# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

Or use a different port:
```bash
uvicorn api.app:app --port 8001
```

---

## Next Steps

Congratulations! ALP is now set up and ready to use.

### Recommended Next Steps:

1. **Add Documents**
   - Copy PDFs to `data/new_books/`
   - Run option `1` (Ingest New Books)

2. **Customize Settings**
   - Edit `config.yaml` for your needs
   - See [Configuration Reference](../configuration/config-reference.md)

3. **Learn to Use ALP**
   - Read the [User Guide](../USER_GUIDE.md)
   - Try asking questions about your documents

### Within Your First Week:

- Ingest 5-10 test documents
- Try all menu options
- Create your first backup
- Review and adjust settings

### Within Your First Month:

- Build your knowledge base (50+ documents)
- Set up automated backups
- Explore advanced features
- Optimize performance for your hardware

---

## Quick Reference

**Start ALP:**
```bash
python main.py
```

**Exit ALP:**
- Select option `0` from menu
- Or press `Ctrl+C`

**Activate Virtual Environment:**
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

**Check Settings:**
- Select option `6` from menu
- Or open `config.yaml` in a text editor

**Edit Settings:**
1. Open `config.yaml`
2. Make changes
3. Save file
4. Restart ALP
