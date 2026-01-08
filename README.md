# ALP: Autonomous Learning Partner

**Version:** 1.0 MVP  
**Description:** A private AI assistant that learns from your PDF books.

---

## What is ALP?

ALP is your personal AI teacher. You give it PDF books to read. Then you can ask it questions. It answers using only the books you gave it.

**Key Features:**
- **Private:** Everything stays on your computer. No internet needed.
- **Smart:** Answers questions from your books only.
- **Safe:** Password protected. Your data is encrypted.
- **Honest:** If it doesn't know, it says "I don't know."

---

## How to Install

### What You Need

1. **Python 3.10** (or newer)
2. **8GB RAM** (minimum)
3. **Windows, Mac, or Linux**

### Installation Steps

**Step 1: Create a Virtual Environment**

Open your terminal or command prompt. Go to the project folder:

```bash
cd alp_project
```

Create a virtual environment:

```bash
python -m venv venv
```

**Step 2: Activate the Virtual Environment**

**On Windows:**
```bash
venv\Scripts\activate
```

**On Mac/Linux:**
```bash
source venv/bin/activate
```

You should see `(venv)` at the start of your command line.

**Step 3: Install Tools**

Install all required tools:

```bash
pip install -r requirements.txt
```

This will take a few minutes. Wait for it to finish.

**Step 4: Verify Installation**

Test that everything works:

```bash
python main.py
```

If you see the ALP welcome screen, installation is complete!

---

## How to Run

### First Time Setup

**Step 1: Start ALP**

```bash
python main.py
```

**Step 2: Create Your Password**

The first time you run ALP, it will ask you to create a master password.

- Use at least 8 characters
- Remember this password! You cannot recover it if you forget.
- This password protects all your data.

**Step 3: Choose What to Do**

You will see a menu with options:

```
1. Ingest New Books (Process PDFs)
2. Chat with Knowledge Base
3. Run Consistency Check
4. Create Backup
5. View Statistics
6. Settings
0. Exit
```

### Adding Books (Ingesting PDFs)

**Step 1: Put PDF Files in the Folder**

Copy your PDF books to this folder:
```
alp_project/data/new_books/
```

**Step 2: Run ALP**

```bash
python main.py
```

**Step 3: Enter Your Password**

**Step 4: Select "1. Ingest New Books"**

ALP will read all PDF files and learn from them. This takes time:
- Small book (100 pages): 2-5 minutes
- Large book (500 pages): 10-20 minutes

Wait until it says "Ingestion complete!"

### Asking Questions (Chat)

**Step 1: Run ALP**

```bash
python main.py
```

**Step 2: Enter Your Password**

**Step 3: Select "2. Chat with Knowledge Base"**

**Step 4: Ask Questions**

Type your question and press Enter. For example:
- "What is the main idea of chapter 3?"
- "Explain the concept of machine learning"
- "What does the author say about climate change?"

ALP will answer using only the books you gave it.

**Step 5: Exit Chat**

Type `exit` or `quit` to return to the main menu.

---

## Note on Speed

ALP works on two types of computers:

### On a Laptop (CPU Mode)
- **Model Used:** TinyLlama (small, 1.1B parameters)
- **Speed:** Slow (30-60 seconds per answer)
- **Why Slow:** Your laptop CPU is not designed for AI
- **Is it Normal:** Yes! This is expected on laptops.

### On a Server with GPU (CUDA Mode)
- **Model Used:** Llama 3 (large, 8B parameters)
- **Speed:** Fast (5-10 seconds per answer)
- **Why Fast:** GPU is designed for AI calculations
- **Where:** College servers, cloud computers with NVIDIA GPUs

**Important:** If ALP is slow on your laptop, this is normal. It still works correctly, just slower.

---

## Common Problems

See `USER_GUIDE.md` for detailed troubleshooting.

**Quick Fixes:**

1. **"Access Denied" Error**
   - You entered the wrong password
   - Try again carefully

2. **"AI is Very Slow"**
   - You are on a laptop (CPU mode)
   - This is normal. Wait 30-60 seconds.

3. **"I Don't Know" to Everything**
   - You didn't add books yet
   - Run "Ingest New Books" first

4. **"Module Not Found" Error**
   - Virtual environment not activated
   - Run: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)

---

## Project Structure

```
alp_project/
├── main.py                  # Start here
├── config.yaml              # Settings
├── requirements.txt         # Required tools
├── README.md               # This file
├── USER_GUIDE.md           # Troubleshooting guide
├── src/                    # Program code
│   ├── utils.py            # Helper functions
│   ├── chat.py             # Question answering
│   ├── ingest.py           # Book processing
│   ├── security.py         # Password & encryption
│   └── audit.py            # Quality checking
├── data/
│   ├── new_books/          # Put PDF books here
│   ├── chroma_db/          # Learned knowledge (database)
│   └── backups/            # Encrypted backups
└── logs/                   # Activity logs
```

---

## What ALP Can Do

### ✅ What It Does Well
- Answer questions from your books
- Show you which book and page the answer came from
- Say "I don't know" when it doesn't have the answer
- Work completely offline (no internet needed)
- Keep your data private and secure

### ❌ What It Cannot Do
- Answer questions about things not in your books
- Browse the internet
- Learn from websites or videos
- Translate languages (unless your books teach translation)
- Write long essays (it gives short, factual answers)

---

## Security Features

- **Password Protection:** Your data is locked with a password
- **Encryption:** Backups are encrypted (scrambled)
- **No Internet:** Everything stays on your computer
- **Audit Logs:** Records all important actions
- **Fail-Safe:** If something breaks, your data is safe

---

## Tips for Best Results

1. **Use Good Books:** Give ALP well-written, clear books
2. **Ask Clear Questions:** Be specific about what you want to know
3. **Check Sources:** ALP shows you which book it used
4. **Be Patient:** On laptops, answers take 30-60 seconds
5. **Backup Regularly:** Use "Create Backup" option monthly

---

## Technical Details

For developers and advanced users:

- **Language:** Python 3.10+
- **AI Model (CPU):** TinyLlama-1.1B-Chat-v1.0
- **AI Model (GPU):** Meta-Llama-3-8B-Instruct
- **Vector Database:** ChromaDB
- **PDF Parser:** PyMuPDF (fitz)
- **Embeddings:** sentence-transformers/all-MiniLM-L6-v2
- **Security:** bcrypt (password hashing), Fernet (encryption)

---

## Getting Help

1. Read `USER_GUIDE.md` for troubleshooting
2. Check `logs/alp.log` for error messages
3. Make sure you followed installation steps exactly
4. Verify Python version: `python --version` (should be 3.10+)

---

## License

Educational project. All rights reserved.

---

## Remember

- ALP only knows what you teach it (the books you give it)
- It works offline - no internet needed
- It's honest - if it doesn't know, it says so
- It's private - your data never leaves your computer

**"Your Second Brain. Feed it knowledge, and it will serve you well."**
