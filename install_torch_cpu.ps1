# Install PyTorch CPU-only version (faster, smaller)
# This is recommended if you don't have a GPU

Write-Host "Installing PyTorch CPU-only version..." -ForegroundColor Yellow
Write-Host "This will uninstall the current torch and install CPU-only version" -ForegroundColor Yellow

# Uninstall current torch
pip uninstall torch torchvision torchaudio -y

# Install CPU-only version from PyPI (much faster)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

Write-Host "`nPyTorch CPU-only installation complete!" -ForegroundColor Green
Write-Host "Testing import..." -ForegroundColor Yellow

python -c "import torch; print(f'torch version: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

