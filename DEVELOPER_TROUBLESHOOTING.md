# ALP Developer Troubleshooting Guide

## 🔧 Common Issues & Solutions

This guide covers common problems developers may encounter when setting up, developing, or deploying the ALP (Autonomous Learning Partner) system.

## 📋 Table of Contents
1. [Setup & Installation Issues](#setup--installation-issues)
2. [API & Backend Issues](#api--backend-issues) 
3. [Frontend Issues](#frontend-issues)
4. [Database & Vector Storage Issues](#database--vector-storage-issues)
5. [Performance Issues](#performance-issues)
6. [Security Issues](#security-issues)
7. [Deployment Issues](#deployment-issues)
8. [Development Environment Issues](#development-environment-issues)

---

## 🔧 Setup & Installation Issues

### Issue: Python Version Incompatibility
**Error**: `Python 3.8+ required` or `Unsupported Python version`

**Solutions**:
```bash
# Check Python version
python --version

# Install correct Python version (Ubuntu/Debian)
sudo apt update
sudo apt install python3.9 python3.9-pip python3.9-venv

# Create virtual environment
python3.9 -m venv alp-env
source alp-env/bin/activate  # Linux/Mac
# alp-env\Scripts\activate  # Windows
```

### Issue: Missing Dependencies
**Error**: `ModuleNotFoundError: No module named 'xyz'`

**Solutions**:
```bash
# Install from pyproject.toml (Recommended)
pip install -e .

# Install from requirements.txt (Legacy)
pip install -r requirements.txt

# Install dev dependencies
pip install -e .[dev]

# Clear pip cache if needed
pip cache purge
pip install -e .
```

### Issue: CUDA/GPU Problems
**Error**: `CUDA out of memory` or `CUDA not available`

**Solutions**:
```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Force CPU mode in config.yaml
model:
  embedding_device: "cpu"
  llm_device: "cpu"

# Reduce batch sizes
model:
  max_batch_size: 4
  max_context_length: 1024
```

---

## 🔧 API & Backend Issues

### Issue: API Server Won't Start
**Error**: `Port 8000 already in use` or `Address already in use`

**Solutions**:
```bash
# Check what's using the port
netstat -tulpn | grep 8000  # Linux
netstat -ano | findstr 8000  # Windows

# Kill the process
sudo kill -9 <PID>  # Linux
taskkill /PID <PID> /F  # Windows

# Use different port
uvicorn api.app:app --host 0.0.0.0 --port 8000

# Kill all Python processes (caution!)
pkill -f uvicorn
```

### Issue: API Key Authentication Fails
**Error**: `401 Unauthorized` or `Invalid API key`

**Solutions**:
```bash
# Set API key environment variable
export ALP_API_KEY="your-secret-key-here"

# Or configure in config.yaml
api:
  api_key: "your-secret-key-here"

# Test with curl
curl -H "X-API-Key: your-secret-key-here" http://localhost:8000/status

# Temporarily disable for development (not recommended for production)
export ALP_API_KEY=""
```

### Issue: Chat Module Not Available
**Error**: `503 Service Unavailable - Chat module not available`

**Solutions**:
```bash
# Check ChromaDB setup
ls -la data/chroma_db/

# Reinitialize database
rm -rf data/chroma_db/
python -c "from src.ingest import IngestionOrchestrator; print('Ingestion module OK')"

# Check model files
ls -la models/  # if using local models

# Verify configuration
python -c "from src.utils import load_config; print(load_config())"
```

---

## 🔧 Frontend Issues

### Issue: Frontend Can't Connect to API
**Error**: `Cannot connect to API` or `CORS error`

**Solutions**:
```bash
# Check API server status
curl http://localhost:8000/health

# Start API with CORS enabled
uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload

# Check firewall settings
sudo ufw status  # Linux
netsh advfirewall show allprofiles  # Windows

# Update frontend API URL
# Edit frontend/index.html or frontend/config.js
let API_URL = 'http://YOUR_SERVER_IP:8000';
```

### Issue: Loading Animation Never Stops
**Error**: Request times out or loading continues indefinitely

**Solutions**:
```bash
# Check API logs
tail -f logs/alp.log

# Increase timeout in frontend
# Edit frontend/index.html
const timeout = 60000;  // 60 seconds

# Check server resources
htop  # Linux
Task Manager  # Windows

# Test with simple query
curl -X POST -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"query": "test"}' \
  http://localhost:8000/chat
```

### Issue: Sources Not Showing in Chat Response
**Error**: No document sources displayed with answers

**Solutions**:
```bash
# Check if documents are ingested
curl -H "X-API-Key: your-key" http://localhost:8000/documents

# Re-ingest documents
curl -X POST -H "X-API-Key: your-key" http://localhost:8000/ingest

# Check ChromaDB directly
python -c "
from src.analytics import get_system_health
health = get_system_health('config.yaml')
print(f'Document count: {health.get(\"document_count\", 0)}')
"

# Adjust retrieval settings
# Edit config.yaml
retrieval:
  k: 5  # Increase retrieved chunks
  min_similarity: 0.3  # Lower threshold
```

---

## 🔧 Database & Vector Storage Issues

### Issue: ChromaDB Corruption
**Error**: `Database corrupted` or `Invalid collection`

**Solutions**:
```bash
# Backup current database
cp -r data/chroma_db/ data/chroma_db_backup_$(date +%Y%m%d)/

# Reinitialize database
rm -rf data/chroma_db/
python -c "
from src.ingest import IngestionOrchestrator
orchestrator = IngestionOrchestrator('config.yaml')
print('Database reinitialized')
"

# Re-ingest documents
python main.py  # Use option 2 for ingestion
```

### Issue: Memory Issues with Large Document Sets
**Error**: `MemoryError` or system becomes unresponsive

**Solutions**:
```bash
# Reduce chunk size
# Edit config.yaml
ingestion:
  chunk_size: 500  # Reduce from default
  chunk_overlap: 50

# Limit batch processing
ingestion:
  batch_size: 10  # Process fewer chunks at once

# Use streaming ingestion
ingestion:
  use_streaming: true
  max_memory_usage: "2GB"

# Monitor memory usage
python -c "
import psutil
print(f'Memory usage: {psutil.virtual_memory().percent}%')
"
```

---

## 🔧 Performance Issues

### Issue: Slow Response Times
**Error**: Queries taking >30 seconds

**Solutions**:
```bash
# Enable GPU acceleration
# Edit config.yaml
model:
  embedding_device: "cuda"
  llm_device: "cuda"

# Optimize retrieval settings
retrieval:
  k: 3  # Reduce retrieved chunks
  min_similarity: 0.5  # Increase threshold

# Use smaller model
model:
  embedding_model: "all-MiniLM-L6-v2"  # Smaller, faster
  llm_model: "microsoft/DialoGPT-small"

# Enable caching
cache:
  enabled: true
  max_size: 1000
  ttl: 3600
```

### Issue: High CPU/Memory Usage
**Error**: System resources maxed out

**Solutions**:
```bash
# Monitor resource usage
python -c "
import psutil
import time
while True:
    print(f'CPU: {psutil.cpu_percent()}%, Memory: {psutil.virtual_memory().percent}%')
    time.sleep(5)
"

# Adjust worker settings
api:
  workers: 2  # Reduce concurrent workers
  max_connections: 100

# Enable performance tuning
# Edit config.yaml
performance:
  auto_tuning: true
  target_response_time: 5.0
  max_memory_usage: "4GB"
```

### Issue: CLARA Deep Mode Problems
**Symptoms**: CLARA-enabled deployments are slow, crash during compression, or never seem to use the deep collection.

**Solutions**:
```bash
# Verify CLARA configuration
python -c "from src.utils import load_config; print(load_config().get('clara', {}))"

# Temporarily disable CLARA (revert to standard RAG)
# Edit config.yaml
clara:
  enabled: false

# Check deep collection contents via analytics
python -c "from src.analytics import AnalyticsEngine; import logging; a = AnalyticsEngine('config.yaml', logging.getLogger('ALP')); print(a.get_system_health().get('deep_collection_count', 0))"

# Lower CLARA workload on CPU-only machines
# Edit config.yaml
clara:
  batch_compression_size: 4
  compression_threshold: 6000
```

---

## 🔧 Security Issues

### Issue: API Key Not Working
**Error**: Authentication failures

**Solutions**:
```bash
# Regenerate API key
python -c "
from src.security import SecurityManager
sm = SecurityManager()
new_key = sm.generate_api_key()
print(f'New API key: {new_key}')
"

# Check API key format
# Should be alphanumeric string, 32+ characters

# Verify configuration
python -c "
from src.utils import load_config
config = load_config()
print(f'API key configured: {bool(config.get(\"api\", {}).get(\"api_key\"))}')
"
```

### Issue: CORS Errors in Browser
**Error**: `Access-Control-Allow-Origin` blocked

**Solutions**:
```bash
# Check CORS configuration in api/app.py
# Should include your frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://your-frontend-url"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Test CORS directly
curl -H "Origin: http://localhost:3000" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: X-API-Key" \
     -X OPTIONS http://localhost:8000/chat
```

---

## 🔧 Deployment Issues

### Issue: Docker Build Fails
**Error**: `Dockerfile not found` or build fails

**Solutions**:
```bash
# Check Dockerfiles exist
ls -la Dockerfile*

# Build with full path
docker build -t alp-backend .
docker build -f Dockerfile.frontend -t alp-frontend .

# Check Dockerfile syntax
docker build --no-cache -t alp-test .

# Debug build process
docker build --progress=plain -t alp-debug .
```

### Issue: Docker Compose Issues
**Error**: Services fail to start or can't communicate

**Solutions**:
```bash
# Check network connectivity
docker network ls
docker network inspect alp-network

# View service logs
docker-compose logs alp-api
docker-compose logs alp-frontend

# Restart services
docker-compose down
docker-compose up --build

# Check service dependencies
docker-compose ps
docker-compose exec alp-api curl http://alp-frontend:3000
```

### Issue: Production Environment Variables
**Error**: Missing configuration in production

**Solutions**:
```bash
# Set production environment variables
export ALP_ENV=production
export ALP_API_KEY="your-production-api-key"
export ALP_LOG_LEVEL=INFO

# Use .env file
cat > .env << EOF
ALP_ENV=production
ALP_API_KEY=your-production-api-key
ALP_LOG_LEVEL=INFO
EOF

# Configure nginx reverse proxy
# /etc/nginx/sites-available/alp
server {
    listen 80;
    server_name your-domain.com;
    
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location / {
        proxy_pass http://localhost:3000;
    }
}
```

---

## 🔧 Development Environment Issues

### Issue: Virtual Environment Problems
**Error**: `venv not activated` or package conflicts

**Solutions**:
```bash
# Recreate virtual environment
rm -rf alp-env/
python3.9 -m venv alp-env
source alp-env/bin/activate
pip install --upgrade pip
pip install -e .

# Check environment
which python
pip list | head -10

# Use conda (alternative)
conda create -n alp python=3.9
conda activate alp
pip install -e .
```

### Issue: IDE/Editor Configuration
**Error**: Linter errors or import resolution issues

**Solutions**:
```bash
# For VS Code
# .vscode/settings.json
{
    "python.defaultInterpreterPath": "./alp-env/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black"
}

# For PyCharm
# Settings > Project > Python Interpreter
# Point to alp-env/bin/python

# Install development dependencies
pip install -e .[dev]
pip install black pylint mypy
```

### Issue: Test Failures
**Error**: Tests not running or failing unexpectedly

**Solutions**:
```bash
# Run single test file
python -m pytest tests/unit/test_chat.py -v

# Run with verbose output
python -m pytest tests/ -v -s

# Check test coverage
python -m pytest tests/ --cov=src --cov-report=html

# Debug specific test
python -m pytest tests/unit/test_chat.py::test_chat_endpoint -v -s

# Run test suite
python tests/run_full_suite.py
```

---

## 📞 Getting Help

### System Information Collection
When reporting issues, provide this information:

```bash
# System info
python --version
pip list | grep -E "(torch|transformers|chroma|fastapi)"

# Configuration
cat config.yaml | head -20

# Logs
tail -50 logs/alp.log

# System resources
free -h  # Linux
df -h    # Disk space
```

### Debug Mode
Enable debug logging:

```yaml
# config.yaml
logging:
  level: DEBUG
  file: "logs/debug.log"
  console: true
```

### Common Debug Commands

```bash
# Test individual components
python -c "from src.chat import create_chat_engine; print('Chat OK')"
python -c "from src.ingest import IngestionOrchestrator; print('Ingest OK')"
python -c "from src.utils import load_config; print('Config OK')"

# Check API endpoints
curl http://localhost:8000/health
curl -H "X-API-Key: your-key" http://localhost:8000/status

# Test database connection
python -c "
import chromadb
client = chromadb.PersistentClient('data/chroma_db')
print('ChromaDB connection OK')
"
```

---

## 🔍 Additional Resources

- [User Guide](USER_GUIDE.md) - End-user documentation
- [Installation Guide](INSTALL_GUIDE.md) - Setup instructions
- [API Documentation](http://localhost:8000/docs) - Interactive API docs
- [Development Reports](docs/reports/) - Technical specifications
- [GitHub Issues](https://github.com/Bobbymkr/alp/issues) - Community support

---

## 🆘 Emergency Procedures

### Complete System Reset
If all else fails:

```bash
# 1. Stop all services
pkill -f uvicorn
docker-compose down

# 2. Backup data
cp -r data/ data_backup_$(date +%Y%m%d)/

# 3. Clean install
rm -rf alp-env/
python3.9 -m venv alp-env
source alp-env/bin/activate
pip install -e .

# 4. Reset database
rm -rf data/chroma_db/

# 5. Restart
python main.py
```

### Performance Recovery
For severely degraded performance:

```bash
# Clear caches
rm -rf .cache/
rm -rf __pycache__/
find . -name "*.pyc" -delete

# Restart services
systemctl restart alp-api  # if using systemd
docker-compose restart

# Monitor recovery
htop
tail -f logs/alp.log
```

---

*Last updated: January 2024*  
*Version: 4.0.0*  
*Maintainers: ALP Development Team*