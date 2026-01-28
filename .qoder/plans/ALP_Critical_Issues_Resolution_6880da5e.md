# ALP Critical Issues Resolution Plan

## Phase 1: Critical Code Implementation (Days 5-7)

### Day 5: Core Functionality - File Discovery
**Target:** Implement `get_pending_files()` in [src/ingest.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/ingest.py#L2451-L2464)

**Implementation Details:**
```python
def get_pending_files(self) -> List[str]:
    """Get list of files pending processing."""
    pending_files = []
    
    # Ensure directory exists
    if not os.path.exists(self.new_books_dir):
        os.makedirs(self.new_books_dir, exist_ok=True)
        return pending_files
    
    # Get all PDF files
    pdf_files = glob.glob(os.path.join(self.new_books_dir, "*.pdf"))
    
    for file_path in pdf_files:
        # Check file size
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            self.logger.warning(f"Skipping {file_path}: exceeds max size")
            continue
        
        # Check for duplicates if enabled
        if self.skip_existing:
            from src.utils.main import calculate_file_hash
            file_hash = calculate_file_hash(file_path)
            if self.chromadb_manager.check_duplicate(file_hash):
                self.logger.info(f"Skipping duplicate: {file_path}")
                continue
        
        pending_files.append(file_path)
    
    return sorted(pending_files, key=os.path.getsize)
```

**Estimated Time:** 2-3 hours development + 1 hour testing

---

### Day 6: Core Functionality - Report Generation
**Target:** Implement `generate_report()` in [src/ingest.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/ingest.py#L2466-L2474)

**Implementation Details:**
```python
def generate_report(self) -> IngestionReport:
    """Generate comprehensive processing report."""
    # Get collection stats
    stats = self.chromadb_manager.get_collection_stats()
    
    # Load processing history
    from src.utils.main import load_processing_history
    history = load_processing_history()
    
    # Calculate metrics
    report = IngestionReport(
        success_count=history.get('statistics', {}).get('total_files_processed', 0),
        failure_count=history.get('statistics', {}).get('failed_files_count', 0),
        total_files=stats.get('document_count', 0),
        total_chunks=stats.get('document_count', 0),
        processing_time=0.0
    )
    
    return report
```

**Estimated Time:** 2-3 hours development + 1 hour testing

---

### Day 7: API Functionality - Document Listing
**Target:** Implement `/documents` endpoint in [api/app.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/api/app.py#L942-L946)

**Implementation Details:**
```python
try:
    # Get collection from ChromaDB
    chroma_config = app_state.config.get("chromadb", {})
    collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
    persist_dir = chroma_config.get("persist_directory", "data/chroma_db")
    
    import chromadb
    client = chromadb.PersistentClient(path=persist_dir)
    collection = client.get_collection(name=collection_name)
    
    # Get all documents
    results = collection.get(limit=1000)
    
    # Extract unique documents by file_path
    seen_files = set()
    for metadata in results.get("metadatas", []):
        if metadata and "file_path" in metadata:
            file_path = metadata["file_path"]
            if file_path not in seen_files:
                seen_files.add(file_path)
                documents.append({
                    "file_path": file_path,
                    "file_name": os.path.basename(file_path),
                    "file_hash": metadata.get("file_hash", ""),
                    "pages": metadata.get("pages", 0),
                    "chunk_id": metadata.get("chunk_id", 0)
                })
    
    total_count = len(documents)
```

**Estimated Time:** 2-3 hours development + 1 hour testing

---

## Phase 2: Configuration Standardization (Day 8)

### Day 8: Port & Environment Configuration

**Critical Issues to Fix:**

#### 1. Port Standardization to 8000
- [config.yaml](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/config.yaml#L149): Change port from 8001 → 8000
- [docker-compose.yml](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/docker-compose.yml#L7): Already 8000 (correct)
- [Dockerfile](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/Dockerfile#L42): Already 8000 (correct)
- [.env.example](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/.env.example#L22): Already 8000 (correct)
- [frontend/config.js](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/frontend/config.js#L12): Change 8001 → 8000

#### 2. Docker Configuration Fixes
- [Dockerfile](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/Dockerfile#L45-L46): Remove duplicate `USER app` line
- [docker-compose.yml](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/docker-compose.yml#L18): Update healthcheck to port 8000

#### 3. Environment Variable Defaults
Update [.env.example](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/.env.example) with production-ready defaults:
- Generate secure `SECRET_KEY` placeholder guidance
- Update `ALP_API_KEY` to show proper format
- Add `EMBEDDING_DEVICE=cpu` (already present)
- Add `LOG_LEVEL=INFO` (already present)

**Estimated Time:** 2-3 hours

---

## Phase 3: Security Hardening (Day 9)

### Day 9: Security Configuration & Defaults

**Critical Security Issues:**

#### 1. Remove Insecure Defaults
- [frontend/config.js](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/frontend/config.js#L17): Change to use environment variable
- [config.yaml](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/config.yaml#L142): Keep environment variable reference

#### 2. Add Security Warning Comments
Add prominent comments in configuration files warning about default keys:
```yaml
# WARNING: REPLACE THIS KEY IN PRODUCTION!
# Generate a secure key: openssl rand -hex 32
api_key: ${ALP_API_KEY:sk-alp-prod-secure-default}
```

#### 3. Create Security Checklist Document
Create `SECURITY_CHECKLIST.md` in docs/ with:
- Pre-deployment security verification steps
- Key generation instructions
- Environment variable configuration
- Network security recommendations

**Estimated Time:** 2-3 hours

---

## Phase 4: Testing & Validation (Day 10)

### Day 10: Comprehensive Testing

**Test Scenarios:**

#### 1. Core Functionality Tests
- `get_pending_files()` with various file scenarios
- `generate_report()` with mock data
- `/documents` API endpoint with ChromaDB data

#### 2. Integration Tests
- End-to-end file processing pipeline
- API authentication with proper keys
- Docker container startup and healthcheck

#### 3. Configuration Validation
- Port consistency across all files
- Environment variable loading
- Frontend-backend communication

**Test Script:** Create `tests/test_audit_fixes.py`

**Estimated Time:** 4-5 hours

---

## Phase 5: Documentation & Deployment (Days 11-12)

### Day 11: Documentation Updates

**Documents to Update:**

1. **[docs/INSTALL_GUIDE.md](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/docs/INSTALL_GUIDE.md)**
   - Correct port references to 8000
   - Add security setup section
   - Include environment variable configuration

2. **[README.md](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/README.md)**
   - Update quick start with correct ports
   - Add security warnings
   - Update feature list with completed items

3. **[docs/USER_GUIDE.md](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/docs/USER_GUIDE.md)**
   - Update API endpoint documentation
   - Add document listing feature
   - Correct configuration examples

**Estimated Time:** 3-4 hours

---

### Day 12: Final Validation & Deployment Readiness

**Final Checklist:**

- [ ] All TODO items resolved
- [ ] Port configuration consistent (8000)
- [ ] Security defaults removed/documented
- [ ] Docker builds successfully
- [ ] docker-compose starts all services
- [ ] API healthcheck passes
- [ ] Frontend connects to backend
- [ ] `/documents` endpoint functional
- [ ] File ingestion pipeline working
- [ ] All tests passing
- [ ] Documentation accurate

**Deployment Test:**
```bash
# Clean start
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d

# Verify
curl http://localhost:8000/health
curl http://localhost:3000
```

**Estimated Time:** 2-3 hours

---

## Risk Mitigation

### High-Priority Risks

1. **ChromaDB Dependency Issues**
   - Mitigation: Test with and without ChromaDB available
   - Fallback: Graceful degradation in `get_pending_files()`

2. **Port Change Breaking Existing Deployments**
   - Mitigation: Document migration path
   - Include version upgrade guide

3. **Security Key Migration**
   - Mitigation: Provide key rotation script
   - Document zero-downtime key update process

---

## Success Metrics

### Code Quality
- Zero TODO/pass placeholders in production code
- 100% test pass rate
- No linting/typing errors

### Configuration
- Single source of truth for port (8000)
- All environment variables documented
- No hardcoded secrets

### Security
- No default keys in production configurations
- Security warnings prominent
- Audit checklist completed

### Operational
- Docker startup < 60 seconds
- API response time < 2 seconds
- Frontend loads successfully
- Document listing functional

---

## Timeline Summary

| Phase | Days | Estimated Hours | Priority |
|-------|------|-----------------|----------|
| Phase 1: Critical Code | 5-7 | 12-15h | CRITICAL |
| Phase 2: Configuration | 8 | 2-3h | CRITICAL |
| Phase 3: Security | 9 | 2-3h | HIGH |
| Phase 4: Testing | 10 | 4-5h | HIGH |
| Phase 5: Documentation | 11-12 | 5-7h | MEDIUM |

**Total Estimated Time:** 25-33 hours across 8 working days

---

## Post-Implementation Verification

After all phases complete, verify:

1. ✅ All 23 audit issues resolved
2. ✅ Production deployment successful
3. ✅ Security checklist passed
4. ✅ Performance benchmarks met
5. ✅ Documentation updated and accurate

The system will be **production-ready** with zero critical blockers.