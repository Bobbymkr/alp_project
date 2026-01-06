#!/bin/bash
# Install PyTorch CPU-only version (faster, smaller)
# This is recommended if you don't have a GPU

echo "Installing PyTorch CPU-only version..."
echo "This will uninstall the current torch and install CPU-only version"

# Uninstall current torch
pip uninstall torch torchvision torchaudio -y

# Install CPU-only version from PyPI (much faster)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

echo ""
echo "PyTorch CPU-only installation complete!"
echo "Testing import..."

python -c "import torch; print(f'torch version: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

