# Installation Guide

This guide shows you how to install ALP step by step.

**Choose your installation method:**

| Method | Difficulty | Time | Recommended For |
|--------|------------|------|-----------------|
| **A. Virtual Environment** | Easy | 15 min | Everyone (Recommended) |
| **B. Docker** | Medium | 10 min | Production, teams |
| **C. Direct Install** | Easy | 10 min | Quick testing only |

---

## Method A: Virtual Environment (Recommended)

This is the best method for most users. It keeps ALP separate from your other Python projects.

### Step 1: Check Python Version

ALP requires Python 3.10 or newer.

```bash
python --version
```

You should see `Python 3.10.x` or higher.

If you have an older version:
- Download from: https://www.python.org/downloads/
- During installation, check "Add Python to PATH"

### Step 2: Download ALP

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
```

### Step 3: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Windows PowerShell Warning:**
If you see "running scripts is disabled on this system", run this first:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Then try `venv\Scripts\activate` again.

**Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**You should see `(venv)` at the start of your command line.**

This means the virtual environment is active.

### Step 4: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**This takes 10-20 minutes.** This is normal because ALP downloads AI models.

**What is being installed:**
- PyTorch (AI framework)
- Transformers (AI models)
- ChromaDB (database)
- FastAPI (web server)
- Other Python packages

### Step 5: Verify Installation

```bash
python -c "import src; print('Installation successful')"
```

If you see "Installation successful", everything is working.

### Step 6: Run ALP

```bash
python main.py
```

You will see the ALP banner and be prompted to create a password.

---

## Method B: Docker

Docker provides a consistent environment that works the same on all systems.

### Prerequisites

- Docker 20.10 or newer
- Docker Compose 1.29 or newer

### Step 1: Download ALP

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
```

### Step 2: Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your settings (optional for basic use).

### Step 3: Start ALP

```bash
docker-compose up -d
```

### Step 4: Access ALP

- Web UI: http://localhost:3000
- API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Common Docker Commands

```bash
# Stop ALP
docker-compose down

# View logs
docker-compose logs -f

# Restart ALP
docker-compose restart

# Update to latest version
docker-compose pull
docker-compose up -d
```

---

## Method C: Direct Install (Quick Testing)

Use this only for quick testing. Not recommended for regular use.

### Step 1: Download ALP

```bash
git clone https://github.com/Bobbymkr/Learning_Partner.git
cd Learning_Partner
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Run ALP

```bash
python main.py
```

**Warning:** This installs packages into your system Python. It may conflict with other projects.

---

## Verify Your Installation

After installing, run these checks:

### Check 1: Virtual Environment

```bash
# Check if venv is active (you should see (venv))
echo $VIRTUAL_ENV   # Mac/Linux
echo %VIRTUAL_ENV%  # Windows
```

### Check 2: Python Imports

```bash
python -c "import src; print('src OK')"
python -c "import chromadb; print('chromadb OK')"
python -c "import torch; print('torch OK')"
```

All should print "OK" with no errors.

### Check 3: Directory Structure

```bash
ls data/
ls logs/
```

You should see these directories. ALP creates them automatically if they do not exist.

### Check 4: Config File

```bash
ls config.yaml
```

This file should exist. It contains all ALP settings.

---

## Configure Settings

After installation, you can customize ALP by editing `config.yaml`.

### Common Settings to Change

**Change the AI Model:**

Open `config.yaml` and find:

```yaml
model:
  llm_model_name: "meta-llama/Meta-Llama-3-8B-Instruct"
```

**Enable GPU (if you have NVIDIA GPU):**

```yaml
model:
  embedding_device: "cuda"
```

**Change Document Processing:**

```yaml
text_processing:
  chunk_size: 500
  chunk_overlap: 50
```

**For more settings, see the [Configuration Reference](../configuration/config-reference.md).**

---

## Post-Installation Checklist

After installation, verify everything works:

- [ ] Python 3.10+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed without errors
- [ ] `python main.py` shows ALP banner
- [ ] Password created successfully
- [ ] Can see main menu (options 0-11)
- [ ] Config file exists (`config.yaml`)

---

## Troubleshooting Installation

### Problem: pip install fails

**Error:**
```
error: Microsoft Visual C++ 14.0 is required
```

**Solution:**

**Windows:**
1. Download Visual C++ Build Tools: https://visualstudio.microsoft.com/visual-cpp-build-tools/
2. Install and restart
3. Try `pip install -r requirements.txt` again

**Linux:**
```bash
sudo apt-get update
sudo apt-get install build-essential python3-dev
```

**Mac:**
```bash
xcode-select --install
```

### Problem: Permission denied

**Error:**
```
PermissionError: [Errno 13] Permission denied
```

**Solution:**
Use virtual environment (Method A). Do not use `sudo` with pip.

### Problem: Python not found

**Error:**
```
python: command not found
```

**Solution:**

**Windows:**
- Make sure Python is in PATH
- Reinstall Python and check "Add Python to PATH"
- Try `py` instead of `python`

**Mac/Linux:**
- Try `python3` instead of `python`

### Problem: Virtual environment won't activate

**Windows PowerShell Error:**
```
cannot be loaded because running scripts is disabled
```

**Solution:**
```powershell
# Run as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then try again
venv\Scripts\Activate.ps1
```

**Alternative for Windows:**
```bash
# Use Command Prompt instead of PowerShell
venv\Scripts\activate.bat
```

### Problem: Installation takes too long

**What's Happening:**
PyTorch is large (2GB+). Download takes time.

**What to Do:**
- Wait patiently
- Check internet connection
- Do not close the terminal

### Problem: Out of disk space

**ALP needs:**
- Minimum: 10 GB
- Recommended: 50 GB

**Check disk space:**
```bash
# Mac/Linux
df -h

# Windows
dir
```

### Problem: CUDA errors (GPU issues)

**If you have GPU but see errors:**

Force CPU mode in `config.yaml`:
```yaml
model:
  embedding_device: "cpu"
```

---

## Next Steps

After successful installation:

1. **[First Run Setup](first-run.md)** - Create password and verify setup
2. **[User Guide](../USER_GUIDE.md)** - Learn how to use ALP
3. **[Configuration Reference](../configuration/config-reference.md)** - Customize settings
4. **[Add Documents](../workflows/ingestion.md)** - Start building your knowledge base

---

## Quick Reference

**Start Virtual Environment:**
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

**Stop Virtual Environment:**
```bash
deactivate
```

**Run ALP:**
```bash
python main.py
```

**Update Dependencies:**
```bash
pip install --upgrade -r requirements.txt
```

**Check Installation:**
```bash
python -c "import src; print('OK')"
```
