# First Run Setup

After installation, complete these steps to configure ALP for first use.

## What Happens on First Run

When you run ALP for the first time:
1. **Directory structure** is created automatically
2. **Master password** is set up (if not already configured)
3. **Configuration file** is validated
4. **Welcome screen** shows your options

## Step-by-Step First Run

### 1. Start ALP

```bash
# From the project directory
python main.py
```

You'll see the ALP banner:
```
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║           🤖 AUTONOMOUS LEARNING PARTNER (ALP) 🤖             ║
║                                                               ║
║              Version: 4.0.0  |  Week 10                      ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

### 2. Set Master Password

If this is your first time, you'll be prompted:

```
🔐 First Run Setup
─────────────────────────────────────────────────
Welcome to ALP! Let's set up your security.

Create a master password (min 8 characters):
> 

Confirm your password:
> 

✓ Master password set successfully!
```

**Password requirements:**
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter  
- At least one number
- Special characters optional

**⚠️ Important:** Store this password safely. If lost, you'll need to reset the entire system.

### 3. Verify Directories

ALP automatically creates this structure:

```
alp-project/
├── data/
│   ├── chroma_db/          # Vector database (ChromaDB)
│   ├── new_books/          # Drop PDFs here for ingestion
│   └── backups/            # Encrypted backups
├── logs/
│   └── alp.log            # Application logs
├── config.yaml            # Main configuration
└── main.py               # Entry point
```

Verify they exist:
```bash
ls -la data/
ls -la logs/
```

### 4. Review Configuration

View your current settings:

```python
python main.py
# Select option 6: "Settings"
```

This shows (read-only):
- Model configuration
- Security settings
- Performance settings
- Feature flags

**To modify settings:** Edit `config.yaml` directly (see [Configuration Reference](../configuration/config-reference.md))

### 5. Configure Environment Variables (Optional)

Create a `.env` file for sensitive settings:

```bash
# Create .env file
cat > .env << 'EOF'
# Required
ALP_API_KEY=sk-alp-your-secure-key-here

# Optional overrides
ALP_LOG_LEVEL=INFO
ALP_DATA_DIR=/custom/data/path
EOF

# Load environment variables
source .env
```

### 6. Test Basic Functionality

**Test 1: Menu Navigation**
```bash
python main.py
```

You should see:
```
Main Menu:
1. Ingest New Books
2. Chat with Knowledge Base
3. Run Consistency Check
4. Create Backup
5. Show Dashboard
6. Settings
7. Manual Auto-Pilot Test
8. Performance Tuning
9. Exit

Select option (1-9): 
```

**Test 2: Dashboard**
```
Select option: 5

📊 System Dashboard
─────────────────────────────────────────────────
Documents Ingested: 0
Total Chunks: 0
Storage Used: 0 MB
System Status: Ready
─────────────────────────────────────────────────
```

**Test 3: Exit**
```
Select option: 9
Goodbye! 👋
```

---

## Configuration Checklist

Use this checklist to verify your setup:

### Essential Configuration
- [ ] Master password set (8+ chars, uppercase, lowercase, number)
- [ ] Directories created (data/, logs/, backups/)
- [ ] config.yaml exists and is valid
- [ ] Can start ALP without errors
- [ ] Can exit ALP cleanly

### Recommended Configuration
- [ ] Review config.yaml settings
- [ ] Set log level (INFO for production, DEBUG for development)
- [ ] Configure backup schedule
- [ ] Set API key (if using API)
- [ ] Test document ingestion with sample PDF

### Advanced Configuration (Optional)
- [ ] Configure GPU/CUDA settings
- [ ] Set up custom model paths
- [ ] Configure authentication settings
- [ ] Set up remote logging
- [ ] Configure email alerts

---

## Quick Configuration Examples

### Change Log Level

Edit `config.yaml`:
```yaml
logging:
  log_level: DEBUG  # Options: DEBUG, INFO, WARNING, ERROR
```

### Change Data Directory

Edit `config.yaml`:
```yaml
paths:
  data_dir: "/path/to/large/drive/data"
  new_books_dir: "/path/to/large/drive/data/new_books"
```

### Enable GPU

Edit `config.yaml`:
```yaml
model:
  embedding_device: "cuda"  # or "cpu"
```

### Set API Key

Edit `config.yaml`:
```yaml
api:
  api_key: "sk-alp-your-secure-key-here"
```

Or use environment variable:
```bash
export ALP_API_KEY="sk-alp-your-secure-key-here"
```

---

## Post-Setup Testing

### Test 1: Add Sample Document

```bash
# Create a simple test PDF
echo "This is a test document for ALP. It contains information about machine learning and AI." > /tmp/test.txt
libreoffice --headless --convert-to pdf /tmp/test.txt --outdir data/new_books/

# Run ingestion
python main.py
# Select option 1: "Ingest New Books"

# Wait for processing...
# Should see: "Successfully processed 1 files"
```

### Test 2: Ask Question

```bash
python main.py
# Select option 2: "Chat with Knowledge Base"

Your question: What is this document about?

# Should see an answer with citations
```

### Test 3: Create Backup

```bash
python main.py
# Select option 4: "Create Backup"

Enter backup password: ********
Backup location [./backups]: 

✓ Backup created successfully: ./backups/alp_backup_20260112_143022.zip
```

---

## Troubleshooting First Run

### Problem: "Permission denied" when creating directories

**Solution:**
```bash
# Fix permissions
chmod 755 data/ logs/ backups/

# Or run with proper user
sudo chown -R $USER:$USER data/ logs/ backups/
```

### Problem: "Config file not found"

**Solution:**
```bash
# Create default config
cp config.example.yaml config.yaml

# Or download default
wget https://raw.githubusercontent.com/your-org/alp/main/config.yaml
```

### Problem: "ImportError: No module named 'src'"

**Solution:**
```bash
# Make sure you're in project root
pwd
# Should end with: alp-project

# Check if src/ directory exists
ls src/

# Run with correct Python path
PYTHONPATH=. python main.py
```

### Problem: Password doesn't meet requirements

**Error:**
```
✗ Password must be at least 8 characters
✗ Password must contain uppercase and lowercase letters
✗ Password must contain at least one number
```

**Solution:** Use a stronger password:
- Example: `MySecure123!`
- Example: `AlpProject2026`

### Problem: "Port already in use" (API mode)

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill it
kill -9 <PID>

# Or use different port
python api/app.py --port 8001
```

---

## Next Steps

Congratulations! ALP is now set up and ready to use.

### Immediate Next Steps:
1. 👉 [CLI Quick Start](../interfaces/cli-quickstart.md) - Learn the main interface
2. 👉 [Document Ingestion](../workflows/ingestion.md) - Add your documents
3. 👉 [Chat & Q&A](../workflows/chat.md) - Start asking questions

### Within First Week:
1. Ingest 5-10 test documents
2. Try all menu options
3. Create your first backup
4. Review and customize config.yaml

### Within First Month:
1. Build your knowledge base (50+ documents)
2. Set up automated backups
3. Explore API for integrations
4. Optimize performance for your hardware

---

## First Run Verification Script

Save this as `first_run_check.sh`:

```bash
#!/bin/bash

echo "=== ALP First Run Verification ==="
echo

# Check directories
echo "1. Checking directories..."
for dir in data logs; do
    if [ -d "$dir" ]; then
        echo "   ✓ $dir/ exists"
    else
        echo "   ✗ $dir/ missing - ALP will create these"
    fi
done

# Check config
echo
echo "2. Checking configuration..."
if [ -f "config.yaml" ]; then
    echo "   ✓ config.yaml found"
else
    echo "   ✗ config.yaml missing"
    exit 1
fi

# Check password file
echo
echo "3. Checking authentication..."
if [ -f "data/.password_hash" ]; then
    echo "   ✓ Master password configured"
else
    echo "   ℹ Master password will be set on first run"
fi

# Test import
echo
echo "4. Testing imports..."
python -c "from src.cli import ALPCLI; print('   ✓ CLI module imports')" || echo "   ✗ Import failed"

# Check disk space
echo
echo "5. Checking disk space..."
python -c "
import shutil
total, used, free = shutil.disk_usage('.')
free_gb = free // (2**30)
if free_gb >= 10:
    print(f'   ✓ {free_gb} GB free (sufficient)')
else:
    print(f'   ⚠ {free_gb} GB free (recommend 10+ GB)')
"

echo
echo "=== Ready to Start ==="
echo "Run: python main.py"
```

Make executable and run:
```bash
chmod +x first_run_check.sh
./first_run_check.sh
```

---

**You're all set!** Start using ALP:
```bash
python main.py
```
