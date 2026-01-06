# Installation Guide - Embedding Generation Dependencies

## Quick Start

### Option 1: Python Script (Recommended - Works in CMD and PowerShell)

```bash
cd alp_project
python install_dependencies.py
```

**Works in:**
- ✅ Windows CMD
- ✅ Windows PowerShell
- ✅ Linux/Mac Terminal
- ✅ Git Bash

### Option 2: PowerShell Script (Windows PowerShell only)

```powershell
cd alp_project
.\install_dependencies.ps1
```

### Option 3: Manual Installation

```bash
# Install TensorFlow
pip install tensorflow

# Install/Upgrade Keras
pip install keras --upgrade

# Install tf-keras (for Keras 3 compatibility)
pip install tf-keras
```

## What Gets Installed

1. **TensorFlow** - Backend for Keras
2. **Keras** - Deep learning framework
3. **tf-keras** - Backwards compatibility for Keras 3
4. **sentence-transformers** - Should work after tf-keras is installed

## Verification

After installation, verify everything works:

```bash
python -c "import tensorflow as tf; print('TensorFlow:', tf.__version__)"
python -c "import keras; print('Keras:', keras.__version__)"
python -c "from sentence_transformers import SentenceTransformer; print('sentence-transformers: OK')"
```

## Running the Test

Once dependencies are installed:

```bash
python test_embedding_with_chunks.py
```

## Troubleshooting

### Issue: "Keras 3 not supported in Transformers"

**Solution:** Install tf-keras
```bash
pip install tf-keras
```

### Issue: TensorFlow installation fails

**Solution:** Try installing a specific version
```bash
pip install tensorflow==2.15.0
```

### Issue: Permission errors

**Solution:** Use `--user` flag
```bash
pip install --user tensorflow keras tf-keras
```

### Issue: Out of memory during installation

**Solution:** Install packages one at a time
```bash
pip install tensorflow
pip install keras --upgrade
pip install tf-keras
```

## Platform-Specific Notes

### Windows
- Use `python` (not `python3`)
- Works in both CMD and PowerShell
- May need to run as Administrator for system-wide installs

### Linux/Mac
- Use `python3` if `python` points to Python 2
- May need `sudo` for system-wide installs
- Consider using a virtual environment

## Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
python install_dependencies.py

# Deactivate when done
deactivate
```

