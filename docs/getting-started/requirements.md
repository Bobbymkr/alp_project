# System Requirements

Before installing ALP, ensure your system meets these requirements.

## Hardware Requirements

### Minimum Requirements
- **CPU:** 4 cores (Intel i5/AMD Ryzen 5 or equivalent)
- **RAM:** 8 GB
- **Storage:** 10 GB free space
- **GPU:** Not required (CPU-only mode works)

### Recommended Requirements
- **CPU:** 8+ cores (Intel i7/AMD Ryzen 7 or better)
- **RAM:** 16 GB
- **GPU:** NVIDIA with 8GB+ VRAM (optional but 10x faster)
- **Storage:** 50 GB free space on SSD

### For Large Document Sets (1000+ documents)
- **CPU:** 12+ cores
- **RAM:** 32 GB
- **Storage:** 200 GB SSD
- **GPU:** NVIDIA with 16GB+ VRAM

## Operating System Compatibility

| OS | Version | Status | Notes |
|----|---------|--------|-------|
| **Windows** | 10/11 | ✅ Fully Supported | Use WSL2 for best performance |
| **macOS** | 10.15+ | ✅ Fully Supported | M1/M2 Macs use Rosetta 2 |
| **Linux** | Ubuntu 20.04+ | ✅ Fully Supported | Recommended for production |
| **Linux** | Debian 11+ | ✅ Supported | - |
| **Linux** | CentOS 8+ | ✅ Supported | - |

## Software Requirements

### Required
- **Python:** 3.10 or higher (3.11 recommended)
- **pip:** 21.0 or higher
- **Git:** For cloning the repository

### Optional (for specific features)
- **Node.js:** 18+ (only for Web UI)
- **Docker:** 20.10+ (for Docker deployment)
- **Docker Compose:** 1.29+ (for multi-container)
- **NVIDIA Drivers:** 470+ (for GPU support)
- **CUDA:** 11.7+ (for GPU acceleration)

## Python Version Check

```bash
# Check Python version
python --version
# Should show 3.10.x or higher

# If you have multiple Python versions
python3 --version

# Install specific version (Ubuntu/Debian)
sudo apt-get install python3.11 python3.11-pip

# Install specific version (macOS with Homebrew)
brew install python@3.11
```

## Disk Space Breakdown

| Component | Size | Notes |
|-----------|------|-------|
| **Base Application** | ~2 GB | Source code and dependencies |
| **AI Models** | ~5-15 GB | LLM and embedding models (downloaded on first run) |
| **Vector Database** | ~1 GB per 1000 docs | ChromaDB storage |
| **Temporary Files** | ~5 GB | Audio processing, backups |
| **User Documents** | Variable | Depends on your PDF collection |

**Total Recommended:** 50 GB for comfortable operation

## Network Requirements

- **Offline Operation:** ALP works 100% offline after initial setup
- **Initial Download:** ~15 GB for AI models (one-time)
- **Updates:** Optional, requires internet
- **YouTube:** Internet required for downloading videos

## Browser Requirements (Web UI)

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## GPU Support Details

### NVIDIA GPUs (Recommended)
```bash
# Check if CUDA is available
python -c "import torch; print(torch.cuda.is_available())"

# Should print: True
```

**Supported GPUs:**
- GTX 1080 Ti or better (6GB+ VRAM)
- RTX 2060 or better (6GB+ VRAM)
- RTX 3060 or better (12GB+ VRAM) - Recommended
- RTX 4090 (24GB VRAM) - Best performance

### macOS Metal (M1/M2/M3)
```bash
# Check Metal support
python -c "import torch; print(torch.backends.mps.is_available())"
```

**Note:** Metal support is experimental and slower than CUDA

### CPU-Only Mode
Works on any modern CPU but is 5-10x slower for:
- Document ingestion (embedding generation)
- Chat responses (LLM inference)

## Checking Your System

Run this diagnostic script:

```bash
python -c "
import sys
import subprocess

print('=== ALP System Check ===')
print()

# Python version
print(f'Python Version: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')
if sys.version_info < (3, 10):
    print('  ❌ Python 3.10+ required')
else:
    print('  ✅ Python version OK')

# Check pip
try:
    result = subprocess.run(['pip', '--version'], capture_output=True, text=True)
    print(f'pip: {result.stdout.strip()}')
    print('  ✅ pip available')
except:
    print('  ❌ pip not found')

# Check disk space
try:
    import shutil
    total, used, free = shutil.disk_usage('.')
    free_gb = free // (2**30)
    print(f'Disk Space: {free_gb} GB free')
    if free_gb < 10:
        print('  ⚠️  Less than 10 GB free')
    else:
        print('  ✅ Disk space OK')
except:
    print('  ⚠️  Could not check disk space')

# Check RAM
try:
    import psutil
    ram_gb = psutil.virtual_memory().total // (2**30)
    print(f'RAM: {ram_gb} GB')
    if ram_gb < 8:
        print('  ⚠️  Less than 8 GB RAM')
    else:
        print('  ✅ RAM OK')
except:
    print('  ⚠️  Could not check RAM (install psutil: pip install psutil)')

# Check GPU
try:
    import torch
    if torch.cuda.is_available():
        print(f'GPU: {torch.cuda.get_device_name(0)}')
        print(f'  VRAM: {torch.cuda.get_device_properties(0).total_memory // (2**30)} GB')
        print('  ✅ CUDA available')
    else:
        print('GPU: Not available')
        print('  ⚠️  Will use CPU (slower)')
except:
    print('GPU: Could not check (PyTorch not installed)')

print()
print('=== Check Complete ===')
"
```

## Platform-Specific Notes

### Windows
- Install Visual C++ Build Tools for some Python packages
- Use PowerShell or Command Prompt (not Git Bash for some operations)
- Windows Defender may slow down first run (exclude project directory)

### macOS
- Install Xcode Command Line Tools: `xcode-select --install`
- For M1/M2 Macs, Rosetta 2 is recommended: `softwareupdate --install-rosetta`
- May need to install Homebrew for dependencies

### Linux
- Install build essentials: `sudo apt-get install build-essential`
- For GPU support, install CUDA toolkit
- Check file descriptor limits: `ulimit -n` (should be 4096+)

## Next Steps

Once you've verified your system meets the requirements:

👉 [Installation Guide](installation.md) - Choose your installation method

Or if you need to upgrade your system:
- **Add more RAM** - Biggest performance improvement
- **Use an SSD** - Essential for large document sets
- **Add a GPU** - 10x speedup for AI operations
