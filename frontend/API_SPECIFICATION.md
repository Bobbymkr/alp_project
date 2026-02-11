# API Specification for Enhanced Frontend

## Overview

This document specifies the API endpoints required to support the enhanced ALP frontend features.

**Base URL:** `http://localhost:8000` (configurable)

**Authentication:** Optional API key via `X-API-Key` header

---

## Endpoints

### 1. File Statistics

Get current counts of documents in different states.

**Endpoint:** `GET /file-stats`

**Response:**
```json
{
    "new": 3,
    "processed": 12,
    "failed": 1,
    "total": 16,
    "last_updated": "2024-01-15T10:30:00Z"
}
```

**Fields:**
- `new`: Number of PDFs in `data/new_books/` waiting to be processed
- `processed`: Number of PDFs successfully archived to `data/processed/`
- `failed`: Number of PDFs that failed processing in `data/failed/`
- `total`: Sum of all documents (new + processed + failed)
- `last_updated`: ISO timestamp of when stats were calculated

**Implementation Notes:**
- Scan directories and count PDF files
- Cache results for 5-10 seconds to avoid excessive I/O
- Update in real-time after ingestion operations

---

### 2. File Upload

Upload PDF files to the new_books directory.

**Endpoint:** `POST /upload`

**Content-Type:** `multipart/form-data`

**Request Body:**
- `file`: PDF file (binary)

**Headers:**
- `X-API-Key`: Optional API key for authentication

**Success Response (200):**
```json
{
    "success": true,
    "filename": "document.pdf",
    "size": 2048576,
    "message": "File uploaded successfully"
}
```

**Error Response (400/500):**
```json
{
    "success": false,
    "error": "Invalid file type. Only PDFs are allowed."
}
```

**Implementation Notes:**
- Validate file type (must be PDF)
- Save to `data/new_books/` directory
- Handle filename conflicts (add timestamp)
- Maximum file size: 100MB (configurable)

---

### 3. Ingest Documents

Process all documents in new_books directory with enhanced status reporting.

**Endpoint:** `POST /ingest`

**Headers:**
- `Content-Type: application/json`
- `X-API-Key`: Optional API key

**Request Body:**
```json
{
    "options": {
        "skip_existing": true,
        "enable_vision": true
    }
}
```

**Success Response (200):**
```json
{
    "success": true,
    "files_processed": 3,
    "chunks_created": 145,
    "processing_time": 45.2,
    "files": [
        {
            "filename": "report.pdf",
            "status": "success",
            "chunks": 45,
            "archived_to": "processed"
        },
        {
            "filename": "error.pdf",
            "status": "failed",
            "error": "Text extraction failed",
            "archived_to": "failed"
        },
        {
            "filename": "duplicate.pdf",
            "status": "duplicate",
            "action": "deleted"
        }
    ],
    "quality": {
        "confidence_score": 0.94,
        "tables_found": 5,
        "tables_parsed": 5,
        "images_found": 2,
        "images_described": 2,
        "warnings": []
    }
}
```

**Fields:**
- `files_processed`: Number of files successfully processed (excludes duplicates)
- `chunks_created`: Total chunks created across all files
- `processing_time`: Total time in seconds
- `files`: Array of individual file results
- `quality`: Aggregate quality metrics from all files

**Error Response (500):**
```json
{
    "success": false,
    "error": "Ingestion pipeline failed",
    "detail": "ChromaDB connection error"
}
```

**Implementation Notes:**
- Process files sequentially for better progress tracking
- Move each file to appropriate archive after processing
- Calculate aggregate quality metrics
- Support real-time progress updates (optional WebSocket)

---

### 4. Archive Listing

List files in archive directories.

**Endpoint:** `GET /archive`

**Query Parameters:**
- `type`: Archive type (`processed` or `failed`)

**Success Response (200):**
```json
{
    "type": "processed",
    "count": 12,
    "files": [
        {
            "name": "report_2024.pdf",
            "size": 2048576,
            "size_formatted": "2.0 MB",
            "created_at": "2024-01-15T10:30:00Z",
            "chunks": 45,
            "quality_score": 0.94
        },
        {
            "name": "data_analysis.pdf",
            "size": 1567000,
            "size_formatted": "1.5 MB",
            "created_at": "2024-01-14T16:45:00Z",
            "chunks": 67,
            "quality_score": 0.89
        }
    ]
}
```

**Error Response (404):**
```json
{
    "error": "Archive type not found",
    "valid_types": ["processed", "failed"]
}
```

**Implementation Notes:**
- Scan `data/processed/` or `data/failed/` directories
- Read metadata from processing history if available
- Sort by date (newest first)
- Limit to 100 files (add pagination if needed)

---

### 5. Restore from Archive

Move files from archive back to new_books for reprocessing.

**Endpoint:** `POST /archive/restore`

**Headers:**
- `Content-Type: application/json`
- `X-API-Key`: Optional API key

**Request Body:**
```json
{
    "files": ["report.pdf", "data.pdf"],
    "source": "processed"
}
```

**Success Response (200):**
```json
{
    "success": true,
    "restored": 2,
    "files": [
        {"name": "report.pdf", "status": "restored"},
        {"name": "data.pdf", "status": "restored"}
    ],
    "message": "2 files restored to new_books/"
}
```

**Error Response (400):**
```json
{
    "success": false,
    "error": "File not found in archive",
    "file": "nonexistent.pdf"
}
```

**Implementation Notes:**
- Validate files exist in specified archive
- Move files to `data/new_books/`
- Handle filename conflicts (add timestamp)
- Update file statistics after restore

---

### 6. System Status (Existing - Enhanced)

Get current system status with additional archive information.

**Endpoint:** `GET /status`

**Enhanced Response:**
```json
{
    "status": "online",
    "version": "1.1.0",
    "total_documents": 145,
    "model": "TinyLlama-1.1B-Chat-v1.0",
    "device": "cpu",
    "archive_stats": {
        "new": 3,
        "processed": 12,
        "failed": 1
    },
    "enhanced_vision": {
        "enabled": true,
        "table_parsing": true,
        "quality_metrics": true
    }
}
```

**Added Fields:**
- `archive_stats`: File counts in each directory
- `enhanced_vision`: Configuration status of enhanced features

---

### 7. Chat (Existing)

Ask questions about documents (unchanged from original).

**Endpoint:** `POST /chat`

**Request Body:**
```json
{
    "question": "What is machine learning?"
}
```

**Response:**
```json
{
    "answer": "Machine learning is a subset of artificial intelligence...",
    "sources": ["book.pdf (page 45)", "paper.pdf (page 12)"]
}
```

---

## Error Handling

### Standard Error Format

All errors follow this format:

```json
{
    "error": "Human-readable error message",
    "detail": "Technical details (optional)",
    "code": "ERROR_CODE"
}
```

### HTTP Status Codes

- **200**: Success
- **400**: Bad Request (invalid parameters)
- **401**: Unauthorized (invalid API key)
- **404**: Not Found
- **500**: Internal Server Error

### Common Error Codes

- `INVALID_FILE_TYPE`: Only PDFs allowed
- `FILE_TOO_LARGE`: Exceeds size limit
- `ARCHIVE_NOT_FOUND`: Invalid archive type
- `INGESTION_FAILED`: Processing pipeline error
- `RESTORE_FAILED`: Could not restore file

---

## Real-time Updates (Optional)

For live progress tracking during ingestion:

**WebSocket Endpoint:** `ws://localhost:8000/ws/ingest`

**Messages:**
```json
// Server → Client
{
    "type": "progress",
    "file": "document.pdf",
    "current": 3,
    "total": 5,
    "percent": 60,
    "chunks": 45
}

{
    "type": "complete",
    "files_processed": 5,
    "chunks_created": 145
}

{
    "type": "error",
    "file": "error.pdf",
    "error": "Text extraction failed"
}
```

---

## Implementation Priority

### Phase 1: Essential (Required for basic functionality)
1. `GET /file-stats` - Show document counts
2. `POST /upload` - Upload PDFs
3. `POST /ingest` - Process documents
4. `GET /status` - System health

### Phase 2: Enhanced Features
5. `GET /archive` - View archived files
6. `POST /archive/restore` - Restore files

### Phase 3: Real-time (Optional)
7. WebSocket for live progress

---

## Security Considerations

### File Upload Security
- Validate file type (magic bytes, not just extension)
- Limit file size (prevent DoS)
- Scan for malware (if possible)
- Sanitize filenames

### Path Traversal Prevention
- Never use user-provided paths directly
- Validate all file operations stay within data directory
- Use pathlib or os.path.join with validation

### API Security
- Rate limiting on upload endpoints
- API key validation if enabled
- CORS configuration for frontend

---

## Testing

### Example cURL Commands

**Get File Stats:**
```bash
curl http://localhost:8000/file-stats
```

**Upload File:**
```bash
curl -X POST \
  -F "file=@document.pdf" \
  http://localhost:8000/upload
```

**Ingest Documents:**
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  http://localhost:8000/ingest
```

**List Archive:**
```bash
curl "http://localhost:8000/archive?type=processed"
```

**Restore Files:**
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"files":["report.pdf"],"source":"processed"}' \
  http://localhost:8000/archive/restore
```

---

## Migration API (Phoenix Migration System)

The Migration API provides enterprise-grade database migration capabilities when changing embedding models. This ensures zero data loss and transparent model upgrades.

### 8. Migration Status

Get current migration status and whether migration is required.

**Endpoint:** `GET /migration/status`

**Headers:**
- `X-API-Key`: API key (if authentication enabled)

**Response:**
```json
{
    "migration_needed": true,
    "read_only_mode": true,
    "current_model": "BAAI/bge-large-en-v1.5",
    "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
    "last_migration": null,
    "last_status": "never_run",
    "is_migrating": false,
    "message": "Migration required: 'sentence-transformers/all-MiniLM-L6-v2' -> 'BAAI/bge-large-en-v1.5'. Call POST /migration/start to begin."
}
```

**Fields:**
- `migration_needed`: Whether database migration is required
- `read_only_mode`: System is in read-only mode until migration completes
- `current_model`: Model currently configured in config.yaml
- `stored_model`: Model used to build existing database
- `is_migrating`: Whether a migration is currently running
- `message`: Human-readable status message

---

### 9. Migration Progress

Get detailed progress of an ongoing migration.

**Endpoint:** `GET /migration/progress`

**Response:**
```json
{
    "status": "migrating",
    "current_file": "document_42.pdf",
    "files_processed": 42,
    "total_files": 92,
    "progress_percent": 45.5,
    "eta_seconds": 180,
    "start_time": "2026-02-03T10:30:00",
    "failed_files_count": 0
}
```

**Fields:**
- `status`: Current phase (idle, checking, backing_up, migrating, validating, completed, failed)
- `progress_percent`: Overall progress (0-100)
- `eta_seconds`: Estimated time remaining

---

### 10. Check Migration

Check if migration is needed and return comparison details.

**Endpoint:** `POST /migration/check`

**Response:**
```json
{
    "migration_needed": true,
    "current_model": "BAAI/bge-large-en-v1.5",
    "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
    "document_count": 156,
    "message": "Migration required: Model changed from 'sentence-transformers/all-MiniLM-L6-v2' to 'BAAI/bge-large-en-v1.5'"
}
```

---

### 11. Start Migration

Trigger the automatic migration process.

**Endpoint:** `POST /migration/start`

**Request Body:**
```json
{
    "background": true,
    "skip_backup": false
}
```

**Parameters:**
- `background`: Run in background thread (recommended: true)
- `skip_backup`: Skip safety backup (dangerous, default: false)

**Response (Background Mode):**
```json
{
    "success": true,
    "message": "Migration started in background. Monitor progress via /migration/status",
    "old_model": "sentence-transformers/all-MiniLM-L6-v2",
    "new_model": "BAAI/bge-large-en-v1.5",
    "progress": {
        "status": "backing_up",
        "current_file": "Creating safety backup...",
        "files_processed": 0,
        "total_files": 92,
        "progress_percent": 5.0
    }
}
```

**Response (Synchronous Mode):**
```json
{
    "success": true,
    "message": "Migration completed successfully!",
    "documents_processed": 92,
    "time_elapsed_seconds": 420.5,
    "old_model": "sentence-transformers/all-MiniLM-L6-v2",
    "new_model": "BAAI/bge-large-en-v1.5",
    "backup_location": "data/backups/migration_backup_20260203_103000",
    "failed_files": [],
    "validation_passed": true
}
```

---

### 12. Stop Migration

Request to stop an ongoing migration (graceful shutdown).

**Endpoint:** `POST /migration/stop`

**Response:**
```json
{
    "success": true,
    "message": "Migration stop requested. The process will halt at the next checkpoint."
}
```

---

### 13. Rollback Migration

Rollback to pre-migration state using the most recent backup.

**Endpoint:** `POST /migration/rollback`

**Response (Success):**
```json
{
    "success": true,
    "message": "Rollback completed successfully",
    "backup_used": "data/backups/migration_backup_20260203_103000"
}
```

**Response (No Backup):**
```json
{
    "success": false,
    "message": "No migration backups found. Cannot rollback."
}
```

---

### 14. Cleanup Backups

Remove migration backups older than the retention period (7 days).

**Endpoint:** `DELETE /migration/cleanup`

**Response:**
```json
{
    "success": true,
    "backups_removed": 3,
    "message": "Removed 3 old migration backups"
}
```

---

### Migration cURL Examples

**Check Migration Status:**
```bash
curl http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-your-key"
```

**Check if Migration Needed:**
```bash
curl -X POST http://localhost:8000/migration/check \
  -H "X-API-Key: sk-alp-your-key"
```

**Start Migration (Background):**
```bash
curl -X POST http://localhost:8000/migration/start \
  -H "Content-Type: application/json" \
  -H "X-API-Key: sk-alp-your-key" \
  -d '{"background": true}'
```

**Monitor Progress:**
```bash
# Run this repeatedly to watch progress
curl http://localhost:8000/migration/progress \
  -H "X-API-Key: sk-alp-your-key"
```

**Rollback (Emergency):**
```bash
curl -X POST http://localhost:8000/migration/rollback \
  -H "X-API-Key: sk-alp-your-key"
```

---

### Migration Configuration

Migration settings in `config.yaml`:

```yaml
migration:
  enabled: true                          # Enable migration system
  auto_migrate: false                      # Semi-automatic mode (manual trigger)
  backup_before_migrate: true             # Create safety backup
  backup_retention_hours: 168             # 7 days retention
  batch_size: 50                          # Files per batch
  validation_similarity_threshold: 0.85   # 85% similarity required
  rollback_on_validation_fail: true         # Auto-rollback if validation fails
  progress_update_interval_files: 5       # Update every 5 files
  progress_update_interval_seconds: 30      # Or every 30 seconds
  memory_cleanup_interval_files: 50         # GC every 50 files
```

**Important Notes:**
1. Migration runs in the background by default (non-blocking)
2. System enters read-only mode when migration is needed
3. Always test migration in development first
4. Backups are kept for 7 days by default
5. Failed files are logged to `logs/migration_failed_files.log`

---

## Frontend Integration

The enhanced frontend (`index_enhanced.html`) expects these endpoints:

```javascript
// File Statistics
fetch(`${API_URL}/file-stats`)
    .then(r => r.json())
    .then(data => updateStats(data));

// Upload
const formData = new FormData();
formData.append('file', file);
fetch(`${API_URL}/upload`, {method: 'POST', body: formData});

// Ingest with Quality Metrics
fetch(`${API_URL}/ingest`, {method: 'POST'})
    .then(r => r.json())
    .then(data => showQualityMetrics(data.quality));

// Archive Listing
fetch(`${API_URL}/archive?type=processed`)
    .then(r => r.json())
    .then(data => displayArchive(data.files));
```

---

## Notes for Backend Developers

1. **File Operations**: Use atomic move operations where possible
2. **Error Handling**: Always return proper HTTP status codes
3. **Logging**: Log all file operations for debugging
4. **Concurrency**: Handle multiple simultaneous uploads safely
5. **Validation**: Strict validation of file types and paths
6. **Performance**: Cache file stats, use async I/O
7. **Cleanup**: Regular cleanup of temp files

---

**Questions?** Refer to main ALP documentation or backend architecture guide.
