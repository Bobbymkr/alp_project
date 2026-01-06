# Autonomous Learning Partner (ALP)

**Version:** 2.0.0  
**Status:** Week 2 Complete - Security Hardening  

> NOTE: This project follows the organization-wide "Project Execution Protocol" found at `../PROTOCOL.md`. Use the `alp_project/scripts/prepare_payload.py` and `alp_project/run_protocol.py` helpers to perform Privacy Shuttle preparation before requesting remote GPU runs.

**Score:** 8.5/10 (Expert Reviewed)

## Overview

The Autonomous Learning Partner (ALP) is a private, offline AI assistant that acts as your "Second Brain." Unlike generic AI assistants, ALP learns exclusively from the books and documents you provide, becoming an expert in exactly what YOU care about.

## Project Vision

Information is everywhere, but wisdom is rare. People buy books and save research papers but never have time to read them all. ALP solves this by acting as a "Digital Student" that continuously masters the curriculum you design, reducing cognitive load and synthesizing high-quality answers from your personal library.

## Key Features

- **Privacy First:** All data stays on your machine - completely offline
- **High Precision:** Answers based ONLY on your approved sources
- **Smart Citations:** Every answer includes source references (book, page)
- **Secure:** Password-protected with encrypted backups
- **Fail-Soft:** Robust error handling - one bad file won't crash the system

## Current Status: Week 2 Complete ✓

### Implemented Features (Week 1-2)

**Foundation (Week 1):**
- ✅ Virtual environment setup
- ✅ Complete folder structure
- ✅ Configuration system (config.yaml)
- ✅ Security module with bcrypt password hashing
- ✅ Encrypted backup system
- ✅ Logging system (file + console)
- ✅ User authentication
- ✅ Main application entry point

**Security Hardening (Week 2):**
- ✅ Rate limiting and lockout protection
- ✅ Password strength validation
- ✅ Audit logging system
- ✅ File permission validation
- ✅ Performance baseline measurement
- ✅ Comprehensive test suite (100% pass rate)

### Coming Soon

- 📅 **Week 3-4:** PDF ingestion and ChromaDB integration
- 📅 **Week 5-6:** RAG (Retrieval-Augmented Generation) chat interface
- 📅 **Week 7-8:** Consistency check and testing suite
- 📅 **Week 9-10:** Documentation and polish
- 📅 **Week 11-12:** Optimization and final delivery

## Installation

### Prerequisites

- Python 3.8 or higher
- NVIDIA GPU with CUDA support (recommended for production)
- 8GB+ RAM
- Windows/Linux/macOS

### Setup Instructions

1. **Clone or navigate to the project:**
   ```bash
   cd alp_project
   ```

2. **Activate the virtual environment:**
   
   **Windows (PowerShell):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   
   **Linux/macOS:**
   ```bash
   source venv/bin/activate
   ```

3. **Verify installation:**
   ```bash
   python test_week1.py
   ```
   
   You should see: `🎉 ALL WEEK 1 TESTS PASSED!`

## Protocol Quickstart

- Verify `.env` is safe: `python scripts/verify_no_env.py --project-root .`
- Make a payload zip: `python scripts/prepare_payload.py --project-root . --output dist/payload.zip`
- GPU mode requires explicit consent: `python run_protocol.py --mode GPU --confirm` or set `GPU_ALLOWED=1` in env
- Follow the full `../PROTOCOL.md` for Phases 1-5.

## Usage

### First Run

1. **Start the application:**
   ```bash
   python main.py
   ```

2. **Set your master password:**
   - Minimum 8 characters
   - This password protects your entire system
   - **IMPORTANT:** Keep it safe - it cannot be recovered if lost

3. **Explore the menu:**
   - View statistics
   - Create backups
   - Check settings

### Subsequent Runs

1. **Start the application:**
   ```bash
   python main.py
   ```

2. **Enter your master password**

3. **Use the menu system** to access features

## Project Structure

```
alp_project/
├── config.yaml              # Centralized configuration
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── test_week1.py           # Week 1 test suite
├── src/
│   ├── __init__.py
│   ├── security.py         # Password hashing, encryption, backups
│   └── utils.py            # Logging, file operations, helpers
├── data/
│   ├── new_books/          # Drop PDFs here (future feature)
│   ├── chroma_db/          # Vector database (future feature)
│   └── backups/            # Encrypted backups
├── tests/
│   └── test_documents/     # Test PDFs (future feature)
└── logs/
    ├── alp.log             # Main log file
    └── failed_processing.txt  # Failed file log
```

## Configuration

Edit `config.yaml` to customize:

- **Model Settings:** LLM and embedding model names
- **RAG Parameters:** Retrieval count, similarity threshold
- **Security:** Authentication requirements, backup settings
- **Performance:** Batch size, timeout, max workers
- **Logging:** Log level, format, file locations

## Security Features

### Password Protection (Week 1 & 2)
- **Bcrypt hashing** with 12 rounds (industry standard)
- **No plain text passwords** stored anywhere
- **Password strength validation** (uppercase, lowercase, digits)
- **Rate limiting** - 3 authentication attempts before lockout
- **Automatic lockout** - 5 minute lockout duration
- **Lockout expiration** - automatic reset after timeout

### Backup Encryption (Week 1)
- **Fernet symmetric encryption** (cryptography library)
- **Automatic backup rotation** (keeps last 5 by default)
- **Encrypted key storage** alongside backups

### Input Sanitization (Week 1)
- **Path traversal prevention** on all file operations
- **Filename sanitization** to prevent security exploits

### Audit Logging (Week 2)
- **Dedicated security audit log** for all security events
- **Timestamp tracking** for forensic analysis
- **Event types:** authentication, password changes, lockouts
- **Separate from application logs** for security

### File Security (Week 2)
- **Cross-platform permission validation** (Windows/Unix)
- **Secure file access checks**
- **Permission mismatch detection**

## Development Roadmap

### Phase 1: Foundation & Security (Weeks 1-2) ✅ COMPLETE
- ✅ Setup environment, folder structure
- ✅ Security module, configuration system
- ✅ Rate limiting and lockout protection
- ✅ Password strength validation
- ✅ Audit logging system
- ✅ Performance baseline
- **Deliverable:** Secured system with production-grade hardening

### Phase 2: Robust Ingestion (Weeks 3-4) 🔄 NEXT
- PDF parsing with PyMuPDF
- ChromaDB integration
- Fail-soft error handling

### Phase 3: Intelligence Mode (Weeks 5-6)
- RAG pipeline implementation
- Chat interface
- Source citations

### Phase 4: Test Suite (Weeks 7-8)
- Comprehensive testing
- Hallucination detection
- Performance benchmarks

### Phase 5: Polish & Documentation (Weeks 9-10)
- User guide
- Code cleanup
- Professional documentation

### Phase 6: Optimization & Metrics (Weeks 11-12)
- Performance tuning
- Statistics dashboard
- Final security audit

## Testing

### Run All Week 1 Tests
```bash
python test_week1.py
```

### Run All Week 2 Tests
```bash
python test_week2.py
```

### Run Performance Baseline
```bash
python performance_baseline.py
```

### Test Individual Modules
```bash
python src/utils.py      # Test utilities
python src/security.py   # Test security module
```

### Check Logs
```bash
# View main log
cat logs/alp.log

# View security audit log
cat logs/security_audit.log

# View performance baseline
cat logs/performance_baseline.yaml

# View failed processing log
cat logs/failed_processing.txt
```

## Troubleshooting

### "Module not found" errors
Make sure the virtual environment is activated:
```bash
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/macOS
```

### "Permission denied" on password file
The password hash file should have restricted permissions. This is normal and secure.

### "Config file not found"
Make sure you're running commands from the `alp_project` directory.

## Project Rules

This project follows strict coding standards:

1. **Simple Naming:** Descriptive variable names
2. **Comments Mandatory:** Every function documented
3. **No Complex Code:** Functions under 30 lines
4. **No Plain Text Passwords:** Always hashed
5. **Backup First:** Before any destructive operations
6. **Fail-Soft Policy:** Log errors, continue processing
7. **Log Everything:** Use logging system, not print()

See `TEAM_RULES.txt` for complete standards.

## Tech Stack

- **Language:** Python 3.8+
- **LLM:** Meta Llama 3 (8B/70B)
- **Vector DB:** ChromaDB
- **Framework:** LangChain
- **Security:** bcrypt, cryptography (Fernet)
- **PDF Parser:** PyMuPDF (fitz)
- **Config:** PyYAML

## Contributing

This is a student project following a 12-week development plan. External contributions are not currently accepted, but feedback is welcome!

## License

Educational project - All rights reserved.

## Acknowledgments

- Expert reviewers who scored this project 8.5/10
- The open-source community for excellent tools (LangChain, ChromaDB, bcrypt)
- Meta AI for Llama 3

## Contact

For questions about this project, refer to the project handbook (`PROJECT_HANDBOOK.txt`).

---

**Remember:** This is your Second Brain. Feed it quality knowledge, and it will serve you well.

*"Information is everywhere, but wisdom is rare. We are building the bridge."*

