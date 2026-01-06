# Installation Instructions for Embedding Generation Test

## Quick Install (PowerShell)

Run the installation script:
```powershell
cd alp_project
.\install_dependencies.ps1
```

## Manual Install

If you prefer to install manually, run these commands in PowerShell:

```powershell
# 1. Install TensorFlow (backend)
pip install tensorflow

# 2. Upgrade Keras
pip install keras --upgrade

# 3. Install tf-keras (for Keras 3 compatibility with Transformers)
pip install tf-keras

# 4. Verify installation
python -c "import keras; print('Keras version:', keras.__version__)"
python -c "from sentence_transformers import SentenceTransformer; print('sentence-transformers available')"
```

## What This Fixes

The issue is that:
- Keras 3 is installed
- Transformers library doesn't fully support Keras 3 yet
- Installing `tf-keras` provides backwards compatibility

## After Installation

Run the full test:
```powershell
python test_embedding_with_chunks.py
```

This will test:
- Text chunking (Day 3)
- Embedding generation (Day 4)
- Full pipeline integration

## Expected Test Output

When dependencies are installed, you should see:
- ✓ Text chunked successfully (3 chunks)
- ✓ Model initialized successfully
- ✓ Embeddings generated (384-dimensional vectors)
- ✓ Similarity calculations working
- ✓ Batch processing verified

## Troubleshooting

If you still see errors:
1. Try restarting your terminal
2. Verify Python version: `python --version` (should be 3.8+)
3. Check if packages are installed: `pip list | findstr "keras tensorflow sentence-transformers"`

