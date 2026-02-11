# Common Issues and Solutions

Quick fixes for the most common problems.

## Installation Issues

### Issue: pip install fails

**Symptoms:**
```
error: Microsoft Visual C++ 14.0 is required
```
or
```
ERROR: Failed building wheel for package
```

**Solutions:**

1. **Update pip:**
```bash
pip install --upgrade pip
```

2. **Install build tools:**

**Windows:**
```bash
# Download and install Visual C++ Build Tools
https://visualstudio.microsoft.com/visual-cpp-build-tools/

# Or use pre-built wheels
pip install --only-binary :all: -r requirements.txt
```

**Linux:**
```bash
sudo apt-get update
sudo apt-get install build-essential python3-dev
```

**macOS:**
```bash
xcode-select --install
brew install gcc
```

3. **Use conda (alternative):**
```bash
conda install -c conda-forge package-name
```

### Issue: Permission denied

**Symptoms:**
```
PermissionError: [Errno 13] Permission denied
```

**Solutions:**

1. **Don't use sudo with pip:**
```bash
# Instead of: sudo pip install
# Use virtual environment:
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. **Fix directory permissions:**
```bash
# Linux/Mac
sudo chown -R $USER:$USER /path/to/alp

# Windows (PowerShell as Admin)
takeown /F C:\path\to\alp /R
```

3. **Install to user directory:**
```bash
pip install --user -r requirements.txt
```

### Issue: ImportError - No module named

**Symptoms:**
```
ImportError: No module named 'src'
```

**Solutions:**

1. **Check you're in project root:**
```bash
pwd
# Should end with: alp-project

# Check if src exists
ls src/
```

2. **Add to Python path:**
```bash
export PYTHONPATH=/path/to/alp-project:$PYTHONPATH
python main.py
```

3. **Install in editable mode:**
```bash
pip install -e .
```

## Runtime Issues

### Issue: CUDA/GPU errors

**Symptoms:**
```
CUDA out of memory
RuntimeError: CUDA error: out of memory
```

**Solutions:**

1. **Switch to CPU mode:**
```yaml
# config.yaml
model:
  embedding_device: "cpu"
```

2. **Clear GPU cache:**
```python
import torch
torch.cuda.empty_cache()
```

3. **Reduce batch size:**
```yaml
performance:
  batch_size: 8  # Lower from 32
```

4. **Force CPU installation:**
```bash
pip uninstall torch
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### Issue: Out of memory (RAM)

**Symptoms:**
```
MemoryError
Killed (process terminated)
System freeze
```

**Solutions:**

1. **Reduce chunk size:**
```yaml
text_processing:
  chunk_size: 300  # Lower from 500
```

2. **Process fewer files at once:**
```bash
# Instead of 100 files, process 10 at a time
for file in *.pdf; do
    cp "$file" data/new_books/
    python main.py  # ingest
    rm data/new_books/*.pdf
done
```

3. **Add swap space (Linux):**
```bash
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

4. **Close other applications**

### Issue: API connection refused

**Symptoms:**
```
curl: (7) Failed to connect to localhost port 8000
Connection refused
```

**Solutions:**

1. **Check if API is running:**
```bash
ps aux | grep uvicorn
# or
curl http://localhost:8000/health
```

2. **Check port availability:**
```bash
# Linux/Mac
lsof -i :8000

# Windows
netstat -ano | findstr :8000
```

3. **Kill process using port:**
```bash
# Find PID
lsof -i :8000

# Kill it
kill -9 <PID>
```

4. **Use different port:**
```bash
uvicorn api.app:app --port 8001
```

5. **Check firewall:**
```bash
# Linux
sudo ufw allow 8000

# Windows - Add inbound rule in Windows Defender Firewall
```

### Issue: Documents not found in chat

**Symptoms:**
```
I don't know based on the provided context
No relevant information found
```

**Solutions:**

1. **Check documents are ingested:**
```bash
python main.py
# Select option 5: "Show Dashboard"
# Check "Documents Ingested" count
```

2. **Run consistency check:**
```bash
python main.py
# Select option 3: "Run Consistency Check"
```

3. **Re-process documents:**
```bash
# Force re-processing
# Edit config.yaml
ingestion:
  skip_existing: false
```

4. **Check document format:**
```bash
# Ensure PDF is text-based, not scanned
pdftotext document.pdf - | head -20

# If no output, use OCR:
ocrmypdf input.pdf output.pdf
```

### Issue: Slow response times

**Symptoms:**
- Chat takes >30 seconds
- Ingestion is very slow
- System unresponsive

**Solutions:**

1. **Enable GPU:**
```yaml
model:
  embedding_device: "cuda"
```

2. **Use lighter model:**
```yaml
model:
  llm_model_name: "TinyLlama/TinyLlama-1.1B"
```

3. **Reduce max tokens:**
```yaml
model:
  llm_max_tokens: 256  # Lower from 512
```

4. **Reduce retrieval:**
```yaml
rag:
  retrieval_top_k: 3  # Lower from 5
```

5. **Check CPU usage:**
```bash
htop
# or
Task Manager (Windows)
```

6. **Enable CLARA compression:**
```yaml
clara:
  enabled: true
  compression_threshold: 4096
```

## Configuration Issues

### Issue: Config file not found

**Symptoms:**
```
FileNotFoundError: config.yaml
```

**Solutions:**

1. **Create from example:**
```bash
cp config.example.yaml config.yaml
```

2. **Download default:**
```bash
curl -o config.yaml https://raw.githubusercontent.com/your-org/alp/main/config.yaml
```

3. **Check file location:**
```bash
ls -la config.yaml
# Should be in project root
```

### Issue: Invalid config YAML

**Symptoms:**
```
yaml.parser.ParserError: invalid syntax
```

**Solutions:**

1. **Validate YAML:**
```bash
python -c "import yaml; yaml.safe_load(open('config.yaml'))"
```

2. **Use online validator:**
https://yaml-online-parser.appspot.com/

3. **Check indentation:**
```yaml
# Correct
paths:
  data_dir: "data"
  
# Incorrect (tabs instead of spaces)
paths:
	data_dir: "data"
```

4. **Reset to default:**
```bash
cp config.example.yaml config.yaml
```

## Authentication Issues

### Issue: Forgot master password

**Symptoms:**
```
Incorrect password
Cannot access ALP
```

**Solutions:**

⚠️ **Warning:** This will reset all data!

```bash
# Remove password hash
rm data/.password_hash

# Restart ALP - will prompt to set new password
python main.py
```

Alternative (keep data):
```bash
# Edit config.yaml
security:
  require_authentication: false
```

### Issue: API key not working

**Symptoms:**
```
401 Unauthorized
Invalid API key
```

**Solutions:**

1. **Check API key in config:**
```yaml
api:
  api_key: "your-actual-key-here"
```

2. **Use environment variable:**
```bash
export ALP_API_KEY="your-actual-key"
```

3. **Include in header:**
```bash
curl -H "X-API-Key: your-key" http://localhost:8000/chat
```

4. **Generate new key:**
```bash
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
```

## Ingestion Issues

### Issue: YouTube download fails

**Symptoms:**
```
ERROR: Video unavailable
ERROR: Private video
```

**Solutions:**

1. **Update yt-dlp:**
```bash
pip install -U yt-dlp
```

2. **Check video is public:**
- Must not be private or age-restricted
- Must not require login

3. **Try alternative URL:**
```
https://youtube.com/watch?v=VIDEO_ID
https://youtu.be/VIDEO_ID
```

4. **Check network:**
```bash
# Test connection
curl -I https://youtube.com
```

### Issue: PDF text extraction fails

**Symptoms:**
```
No text extracted
Empty chunks created
```

**Solutions:**

1. **Check if scanned PDF:**
```bash
pdftotext document.pdf - | wc -w
# If 0 words, it's a scanned image
```

2. **Run OCR:**
```bash
pip install ocrmypdf
ocrmypdf input.pdf output.pdf
```

3. **Enable Vision Mode:**
```yaml
universal_ingestion:
  vision:
    enabled: true
    force_vision_mode: true
```

4. **Check PDF is not corrupted:**
```bash
pdfinfo document.pdf
```

## Docker Issues

### Issue: Container won't start

**Symptoms:**
```
Error response from daemon: Container stopped
Cannot start container
```

**Solutions:**

1. **Check logs:**
```bash
docker-compose logs alp-api
```

2. **Rebuild containers:**
```bash
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

3. **Check port conflicts:**
```bash
lsof -i :8000
lsof -i :3000
```

4. **Check volume permissions:**
```bash
# Linux/Mac
sudo chown -R $USER:$USER data/ logs/
```

### Issue: Data not persisting

**Symptoms:**
- Documents disappear after restart
- Settings not saved

**Solutions:**

1. **Use volumes:**
```yaml
# docker-compose.yml
volumes:
  - ./data:/app/data
  - ./logs:/app/logs
```

2. **Don't use `-v` flag:**
```bash
# Removes volumes - DON'T DO THIS
docker-compose down -v

# Use instead:
docker-compose down
```

3. **Backup data before updates:**
```bash
docker-compose exec alp-api python main.py
# Select option 4: Create Backup
```

## Web UI Issues

### Issue: npm install fails

**Symptoms:**
```
npm ERR! code EACCES
npm ERR! permission denied
```

**Solutions:**

1. **Clear npm cache:**
```bash
npm cache clean --force
```

2. **Delete node_modules:**
```bash
rm -rf node_modules package-lock.json
npm install
```

3. **Use nvm:**
```bash
# Install nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash

# Install Node 18
nvm install 18
nvm use 18
```

### Issue: Frontend won't build

**Symptoms:**
```
Build failed
TypeScript errors
```

**Solutions:**

1. **Check TypeScript:**
```bash
cd frontend-v2
npm run typecheck
```

2. **Fix lint errors:**
```bash
npm run lint
```

3. **Update dependencies:**
```bash
npm update
```

4. **Clean build:**
```bash
rm -rf dist/
npm run build
```

## Quick Diagnostic Commands

Run these to diagnose issues:

```bash
# Check Python version
python --version

# Check installed packages
pip list | grep -E "(torch|transformers|chromadb)"

# Check disk space
df -h

# Check memory
free -h

# Check GPU
nvidia-smi

# Check logs
tail -f logs/alp.log

# Test config
python -c "from src.utils import load_config; print(load_config())"

# Test imports
python -c "import src; print('✓ OK')"

# Check ports
netstat -tulpn | grep -E "(8000|3000)"

# Check processes
ps aux | grep -E "(python|uvicorn|node)"
```

## Getting Help

If none of these solutions work:

1. **Check logs:**
```bash
tail -n 100 logs/alp.log
```

2. **Run diagnostic:**
```bash
python -c "
import sys
print(f'Python: {sys.version}')
print(f'Platform: {sys.platform}')

import torch
print(f'PyTorch: {torch.__version__}')
print(f'CUDA: {torch.cuda.is_available()}')
"
```

3. **Create issue with:**
   - Error message
   - Steps to reproduce
   - System information
   - Relevant log excerpts

## Next Steps

👉 [Performance Issues](performance.md) - Speed and memory optimization
👉 [Error Messages](errors.md) - Understanding specific errors
👉 [API Troubleshooting](../interfaces/api-troubleshooting.md) - API-specific issues
