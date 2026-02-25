# Installation Guide

Choose the installation method that best fits your needs:

| Method | Best For | Difficulty | Time | Internet |
|--------|----------|------------|------|----------|
| **A. Virtual Environment** ⭐ | Most users | Easy | 10 min | Required |
| **B. Direct Install** | Quick testing | Easy | 5 min | Required |
| **C. Docker** | Production, teams | Medium | 5 min | Required |
| **D. Development** | Contributors | Hard | 20 min | Required |

---

## Method A: Virtual Environment (Recommended) ⭐

This is the recommended method for most users. It isolates ALP's dependencies from your system Python.

### Step 1: Clone Repository

```bash
# Clone the repository
git clone https://github.com/your-org/alp.git

# Enter directory
cd alp
```

### Step 2: Create Virtual Environment

**Windows:**
```powershell
# Create virtual environment
python -m venv venv

# Activate it
venv\Scripts\activate

# You should see: (venv) in your prompt
```

**Linux/macOS:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# You should see: (venv) in your prompt
```

### Step 3: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install ALP requirements
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed ...
```

### Step 4: Verify Installation

```bash
# Test import
python -c "import src; print('✓ ALP imported successfully')"

# Check version
python main.py --version
```

### Step 5: First Run

```bash
# Start ALP
python main.py
```

You'll see the ALP banner and be prompted to set up your master password.

**To deactivate virtual environment later:**
```bash
deactivate
```

---

## Method B: Direct Installation (Quick Testing)

Use this for quick testing only. Not recommended for production use.

### Installation

```bash
# Clone repository
git clone https://github.com/your-org/alp.git
cd alp

# Install directly to system Python
pip install -r requirements.txt

# Run
python main.py
```

**⚠️ Warning:** This installs packages into your system Python, which may conflict with other projects.

---

## Method C: Docker (Easiest for Production)

Docker provides a consistent, isolated environment that works the same everywhere.

### Prerequisites
- Docker 20.10+
- Docker Compose 1.29+

### Quick Start

```bash
# Clone repository
git clone https://github.com/your-org/alp.git
cd alp

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

**Access points:**
- Web UI: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Docker Commands

```bash
# Stop services
docker-compose down

# Stop and remove data
docker-compose down -v

# Update to latest version
docker-compose pull
docker-compose up -d

# View running containers
docker-compose ps

# Shell into container
docker-compose exec alp-api /bin/bash
```

👉 For detailed Docker configuration, see [Docker Quick Start](../interfaces/docker-quickstart.md)

---

## Method D: Development Setup

For contributors and developers who want to modify ALP.

### Prerequisites
- Git
- Python 3.10+
- Node.js 18+ (for frontend)

### Step 1: Clone Repository

```bash
# Clone with full history
git clone https://github.com/your-org/alp.git

# Or fork first, then clone your fork
git clone https://github.com/YOUR-USERNAME/alp.git

cd alp
```

### Step 2: Setup Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (see Method A for OS-specific commands)
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install all dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -r requirements-test.txt
```

### Step 3: Setup Frontend

```bash
# Navigate to frontend
cd frontend-v2

# Install Node.js dependencies
npm install

# Build frontend
npm run build

# Return to root
cd ..
```

### Step 4: Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/test_chat.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

### Step 5: Start Development Server

```bash
# Terminal 1: Start API
python api/app.py

# Terminal 2: Start frontend (in another terminal)
cd frontend-v2
npm run dev

# Terminal 3: Start CLI (optional)
python main.py
```

**Access points:**
- CLI: Terminal running main.py
- API: http://localhost:8000
- Web UI: http://localhost:3000

---

## Post-Installation Checklist

After installation, verify everything works:

### 1. Check CLI Works
```bash
python main.py
# Should show ALP menu
# Type 'exit' to quit
```

### 2. Check API Works
```bash
# Start API server
python api/app.py &

# Test health endpoint
curl http://localhost:8000/health
# Should return: {"status": "healthy"}
```

### 3. Check Directories Created
```bash
ls data/
# Should see: backups/  chroma_db/  new_books/

ls logs/
# Should see: alp.log
```

### 4. Test Ingestion
```bash
# Create test PDF directory
mkdir -p data/new_books

# Copy a test PDF
cp ~/Downloads/sample.pdf data/new_books/

# Run ingestion
python main.py
# Select option 1: "Ingest New Books"
```

### 5. Test Chat
```bash
python main.py
# Select option 2: "Chat with Knowledge Base"
# Ask: "What is this document about?"
```

---

## Installation Troubleshooting

### Problem: pip install fails

**Solution:**
```bash
# Update pip first
pip install --upgrade pip

# If on Windows, install Visual C++ Build Tools
# Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

# If on Linux, install build essentials
sudo apt-get update
sudo apt-get install build-essential python3-dev

# Try installing with pre-built wheels
pip install --only-binary :all: -r requirements.txt
```

### Problem: Permission denied

**Solution:**
```bash
# Don't use sudo with pip
# Instead, use virtual environment (Method A)

# Or install to user directory
pip install --user -r requirements.txt
```

### Problem: ImportError: No module named 'src'

**Solution:**
```bash
# Make sure you're in the project root
cd alp

# Verify you're in right directory
ls main.py

# Run with Python module syntax
python -m src.cli
```

### Problem: CUDA errors (GPU issues)

**Solution:**
```bash
# Force CPU mode in config.yaml
model:
  embedding_device: "cpu"

# Or uninstall torch and reinstall CPU version
pip uninstall torch
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

---

## Next Steps

After successful installation:

👉 [First Run Setup](first-run.md) - Configure ALP and set up authentication

👉 [CLI Quick Start](../interfaces/cli-quickstart.md) - Start using ALP in 5 minutes

👉 [Document Ingestion](../workflows/ingestion.md) - Add your first documents

---

## Installation Verification Script

Run this script to verify your installation:

```bash
#!/bin/bash
# save as: verify_installation.sh

echo "=== ALP Installation Verification ==="
echo

# Check Python
echo "✓ Python version:"
python --version

# Check pip
echo "✓ pip version:"
pip --version

# Check virtual environment
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo "✓ Virtual environment active: $VIRTUAL_ENV"
else
    echo "⚠ Virtual environment NOT active (recommended)"
fi

# Check imports
echo
echo "✓ Checking Python imports..."
python -c "import src; print('  ✓ src package imported')"
python -c "import chromadb; print('  ✓ chromadb imported')"
python -c "import torch; print('  ✓ torch imported')"
python -c "import transformers; print('  ✓ transformers imported')"

# Check directories
echo
echo "✓ Checking directory structure..."
for dir in data backups logs; do
    if [ -d "$dir" ]; then
        echo "  ✓ $dir/ exists"
    else
        echo "  ✗ $dir/ missing"
    fi
done

# Check config
echo
echo "✓ Checking configuration..."
if [ -f "config.yaml" ]; then
    echo "  ✓ config.yaml found"
else
    echo "  ✗ config.yaml missing"
fi

echo
echo "=== Verification Complete ==="
```

Make it executable and run:
```bash
chmod +x verify_installation.sh
./verify_installation.sh
```
