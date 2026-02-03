# Phoenix Migration System

## Table of Contents
1. [Overview](#overview)
2. [Key Features](#key-features)
3. [Architecture](#architecture)
4. [Configuration](#configuration)
5. [API Endpoints](#api-endpoints)
6. [Usage Workflow](#usage-workflow)
7. [Safety & Rollback](#safety--rollback)
8. [Troubleshooting](#troubleshooting)

---

## Overview

The **Phoenix Migration System** is a production-grade feature that enables automatic database migration when embedding models change. Named "Phoenix" to symbolize the system's ability to rebuild the knowledge base from its source files—rising from the ashes like the mythical bird.

### Purpose

When you change the embedding model in your configuration (e.g., upgrading from `all-MiniLM-L6-v2` to a more powerful model), the existing vector database becomes incompatible. The Phoenix Migration System automatically detects this change and provides a safe, zero-downtime migration path that:

1. **Preserves all source documents** by re-ingesting from original files
2. **Maintains data integrity** through comprehensive validation
3. **Provides rollback capabilities** in case of failures
4. **Ensures zero data loss** with automatic backup creation
5. **Offers transparent user experience** with real-time progress tracking

### When Migration is Needed

Migration is automatically triggered when:

- **Model Name Changes**: The `embedding_model_name` in config differs from the stored state
- **Model Fingerprint Changes**: Same model name but different files/versions detected
- **First Run**: Initial database creation requires migration setup

---

## Key Features

### 1. Semi-Automatic Migration Detection

The system operates in **semi-automatic mode** by default:

- **Automatic Detection**: Continuously monitors configuration changes
- **Read-Only Lock**: Enforces read-only mode when migration is detected
- **Manual Trigger**: Requires administrator approval to start migration

```
Flow: Config Change → Detection → Read-Only Mode → Admin Trigger → Migration
```

### 2. 7-Day Backup Retention

All migrations create safety backups automatically:

- **Automatic Backups**: Full database backup created before migration
- **168-Hour Retention**: Backups retained for 7 days (configurable)
- **Cleanup Endpoint**: API endpoint to manually purge old backups
- **Storage Location**: `data/backups/migration_backup_YYYY-MM-DD_HH-MM-SS/`

### 3. Atomic Collection Swaps

The migration uses atomic operations to minimize downtime:

- **Temporary Collection**: New embeddings created in temporary collection
- **Zero-Downtime Swap**: Atomic rename operation switches collections
- **Rollback Safety**: Original collection preserved until validation passes

### 4. Background Processing with Progress Tracking

Long-running migrations run in background threads:

- **Non-Blocking**: API remains responsive during migration
- **Real-Time Progress**: Monitor progress via `/migration/progress` endpoint
- **ETA Calculation**: Estimated completion time based on processing rate
- **Graceful Stop**: Can request stop at next checkpoint

### 5. Rollback Capabilities

Comprehensive rollback support for disaster recovery:

- **Automatic Rollback**: Auto-rollback if validation fails (configurable)
- **Manual Rollback**: Admin-triggered rollback to any backup
- **One-Click Restore**: Single API call restores previous state
- **State Preservation**: Maintains migration state history

### 6. Safety Validations

Multi-layer validation ensures data integrity:

- **Document Count Validation**: Verifies document counts match (with tolerance)
- **Semantic Similarity Check**: Spot-check queries return similar results
- **Source File Validation**: All source files verified before migration
- **Failed File Tracking**: Comprehensive logging of files that fail processing

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Phoenix Migration System                    │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   API Layer    │  │  State Manager│  │  Lock Manager │     │
│  │  (8 endpoints) │  │ (Persistence) │  │  (Concurrency)│     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │    Phase 1   │  │    Phase 2   │  │    Phase 3   │     │
│  │   Validate   │  │   Backup     │  │   Migrate    │     │
│  │ Source Files │  │   Database   │  │  (Re-ingest) │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐                        │
│  │    Phase 4   │  │    Phase 5   │                        │
│  │   Validate   │  │   Finalize   │                        │
│  │   Results    │  │   State      │                        │
│  └──────────────┘  └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

### State Tracking

The migration state is persisted to `data/migration_state.json`:

```json
{
  "embedding_model_name": "sentence-transformers/all-MiniLM-L6-v2",
  "embedding_model_fingerprint": "a1b2c3d4e5f67890",
  "migration_version": "1.0.0",
  "last_migration_timestamp": "2025-01-15T10:30:00",
  "last_migration_status": "completed",
  "collection_fingerprints": {},
  "migration_needed": false,
  "read_only_mode": false,
  "last_check_timestamp": "2025-01-15T10:35:00"
}
```

**State Fields:**

- `embedding_model_name`: Model used for current database
- `embedding_model_fingerprint`: Hash to detect file changes
- `migration_version`: Schema version for future compatibility
- `last_migration_timestamp`: ISO timestamp of last successful migration
- `last_migration_status`: Status: `completed`, `failed`, `rolled_back`, `never_run`
- `migration_needed`: Boolean flag indicating migration required
- `read_only_mode`: System lock preventing writes during migration

### Locking Mechanism

Prevents concurrent migrations using file-based locking:

```python
# Lock file: data/migration.lock
# Contains: ISO timestamp when lock was acquired
# Auto-expiry: Locks older than 1 hour are considered stale
```

**Lock States:**

- **Unlocked**: Ready to start migration
- **Locked**: Migration in progress (prevents new starts)
- **Stale**: Lock older than 1 hour (auto-cleared)

### Atomic Operations

The migration follows a 5-phase atomic workflow:

#### Phase 1: Validate Source Files (5%)

- Extract all source file paths from current database
- Verify files exist on filesystem
- Fail if no valid source files found
- Log warnings for missing files

#### Phase 2: Create Backup (5%)

- Copy entire database to `data/backups/migration_backup_TIMESTAMP/`
- Verify backup integrity
- Store backup path for potential rollback

#### Phase 3: Re-ingest (80%)

- Create temporary collection: `temp_migration_TIMESTAMP`
- Process each source file with new embedding model
- Update progress every 5 files or 30 seconds
- Memory cleanup every 50 files
- Handle failures gracefully (continue on error)

#### Phase 4: Validate (5%)

- Run validation queries against new collection
- Check semantic similarity threshold (default: 85%)
- Document count verification
- Optional: Auto-rollback on validation failure

#### Phase 5: Finalize (5%)

- Perform atomic collection swap
- Update migration state
- Clear read-only mode
- Release lock
- Log completion

---

## Configuration

All migration settings are configured in `config.yaml` under the `migration:` section.

### Configuration Reference

```yaml
migration:
  # Core Settings
  enabled: true                          # Enable/disable migration system
  auto_migrate: false                    # Auto-start migration (dangerous!)
  backup_before_migrate: true             # Always create backup
  backup_retention_hours: 168            # 7 days retention
  
  # Processing Settings
  batch_size: 50                         # Files per batch
  temp_collection_prefix: "temp_migration_"  # Prefix for temp collections
  state_file: data/migration_state.json  # State persistence file
  lock_file: data/migration.lock         # Lock file path
  failed_files_log: logs/migration_failed_files.log  # Failed file log
  
  # Validation Settings
  validation_queries:                     # Test queries for validation
    - "What is this document about?"
    - "List the main topics covered"
  validation_similarity_threshold: 0.85   # 85% similarity required
  rollback_on_validation_fail: true       # Auto-rollback on failure
  
  # Progress Tracking
  progress_update_interval_files: 5       # Update every N files
  progress_update_interval_seconds: 30    # Or every N seconds
  
  # Memory Management
  memory_cleanup_interval_files: 50       # Force GC every N files
  
  # Rollback Window
  rollback_window_hours: 24              # Keep temp collections for N hours
```

### Configuration Options Detailed

#### Core Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enabled` | boolean | `true` | Master switch for migration system |
| `auto_migrate` | boolean | `false` | **DANGEROUS**: Auto-start migration on detection. Never enable in production without testing. |
| `backup_before_migrate` | boolean | `true` | Create safety backup before migration |
| `backup_retention_hours` | integer | `168` | Backup retention period (7 days = 168 hours) |

#### Processing Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `batch_size` | integer | `50` | Number of files to process in each batch |
| `temp_collection_prefix` | string | `temp_migration_` | Prefix for temporary ChromaDB collections |
| `state_file` | string | `data/migration_state.json` | Path to migration state file |
| `lock_file` | string | `data/migration.lock` | Path to lock file |
| `failed_files_log` | string | `logs/migration_failed_files.log` | Path to failed files log |

#### Validation Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `validation_queries` | list | `["What is this document about?"]` | Queries to test semantic similarity |
| `validation_similarity_threshold` | float | `0.85` | Minimum similarity score (0.0-1.0) |
| `rollback_on_validation_fail` | boolean | `true` | Automatically rollback if validation fails |

#### Progress & Memory Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `progress_update_interval_files` | integer | `5` | Update progress every N files |
| `progress_update_interval_seconds` | integer | `30` | Update progress every N seconds |
| `memory_cleanup_interval_files` | integer | `50` | Force garbage collection every N files |
| `rollback_window_hours` | integer | `24` | How long to keep temporary collections |

---

## API Endpoints

The Phoenix Migration System exposes 8 REST API endpoints for complete migration control.

### Base URL

```
All endpoints: /migration/*
Authentication: API key required (header: X-API-Key)
```

### 1. GET /migration/status

**Description**: Get current migration status and system state.

**Response Model**: `MigrationStatusResponse`

**Example Response:**
```json
{
  "migration_needed": true,
  "read_only_mode": true,
  "current_model": "sentence-transformers/all-mpnet-base-v2",
  "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
  "last_migration": "2025-01-10T14:22:00",
  "last_status": "completed",
  "is_migrating": false,
  "message": "Migration required: 'sentence-transformers/all-MiniLM-L6-v2' -> 'sentence-transformers/all-mpnet-base-v2'. Call POST /migration/start to begin."
}
```

**Status Codes:**
- `200`: Success
- `500`: Internal error retrieving status
- `503`: Migration system unavailable

### 2. GET /migration/progress

**Description**: Get detailed progress information during active migration.

**Response Model**: `MigrationProgressDetail` or `null`

**Example Response (During Migration):**
```json
{
  "status": "migrating",
  "current_file": "/data/documents/report_2024.pdf",
  "files_processed": 45,
  "total_files": 128,
  "progress_percent": 35.2,
  "eta_seconds": 420,
  "start_time": "2025-01-15T10:30:00",
  "failed_files_count": 0
}
```

**Example Response (No Active Migration):**
```json
null
```

**Status Codes:**
- `200`: Success
- `500`: Internal error

### 3. POST /migration/check

**Description**: Check if migration is needed and get document count.

**Response Model**: `MigrationCheckResponse`

**Example Response:**
```json
{
  "migration_needed": true,
  "current_model": "sentence-transformers/all-mpnet-base-v2",
  "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
  "document_count": 1250,
  "message": "Migration required: Model changed from 'sentence-transformers/all-MiniLM-L6-v2' to 'sentence-transformers/all-mpnet-base-v2'"
}
```

**Status Codes:**
- `200`: Success
- `500`: Internal error

### 4. POST /migration/start

**Description**: Start the migration process.

**Request Model**: `MigrationStartRequest`

```json
{
  "background": true,
  "skip_backup": false
}
```

**Parameters:**
- `background` (boolean, default: `true`): Run in background thread
- `skip_backup` (boolean, default: `false`): Skip backup creation (**dangerous**)

**Response Model**: `MigrationResultResponse`

**Example Response (Background Mode):**
```json
{
  "success": true,
  "message": "Migration started in background. Monitor progress via /migration/status",
  "documents_processed": 0,
  "time_elapsed_seconds": 0.0,
  "old_model": "sentence-transformers/all-MiniLM-L6-v2",
  "new_model": "sentence-transformers/all-mpnet-base-v2",
  "backup_location": "data/backups/migration_backup_2025-01-15_10-30-00",
  "failed_files": [],
  "validation_passed": false,
  "progress": {
    "status": "checking",
    "current_file": "Validating source files...",
    "files_processed": 0,
    "total_files": 128,
    "progress_percent": 5.0,
    "eta_seconds": null,
    "start_time": "2025-01-15T10:30:00",
    "failed_files_count": 0
  }
}
```

**Example Response (Sync Mode):**
```json
{
  "success": true,
  "message": "Migration completed successfully!",
  "documents_processed": 128,
  "time_elapsed_seconds": 1847.3,
  "old_model": "sentence-transformers/all-MiniLM-L6-v2",
  "new_model": "sentence-transformers/all-mpnet-base-v2",
  "backup_location": "data/backups/migration_backup_2025-01-15_10-30-00",
  "failed_files": [],
  "validation_passed": true
}
```

**Status Codes:**
- `200`: Migration started or completed
- `400`: Migration not needed or invalid request
- `409`: Migration already in progress
- `500`: Internal error

### 5. POST /migration/stop

**Description**: Request to stop an ongoing migration.

**Response Model**: `MigrationResultResponse`

**Example Response:**
```json
{
  "success": true,
  "message": "Migration stop requested. The process will halt at the next checkpoint.",
  "documents_processed": 0,
  "time_elapsed_seconds": 0,
  "old_model": "",
  "new_model": "",
  "backup_location": "",
  "failed_files": [],
  "validation_passed": false
}
```

**Status Codes:**
- `200`: Stop requested
- `500`: Internal error

### 6. POST /migration/rollback

**Description**: Rollback to the most recent pre-migration backup.

**Response Model**: `RollbackResponse`

**Example Response (Success):**
```json
{
  "success": true,
  "message": "Rollback completed successfully using backup: data/backups/migration_backup_2025-01-15_10-30-00",
  "backup_used": "data/backups/migration_backup_2025-01-15_10-30-00"
}
```

**Example Response (Failure):**
```json
{
  "success": false,
  "message": "No migration backups found. Cannot rollback.",
  "backup_used": null
}
```

**Status Codes:**
- `200`: Rollback successful
- `404`: No backup available
- `500`: Internal error

### 7. DELETE /migration/cleanup

**Description**: Remove old migration backups older than retention period.

**Response Model**: `Dict[str, Any]`

**Example Response:**
```json
{
  "success": true,
  "backups_removed": 3,
  "message": "Removed 3 old migration backups"
}
```

**Status Codes:**
- `200`: Cleanup completed
- `500`: Internal error

### 8. GET /migration/health

**Description**: Quick health check for migration system availability.

**Response Model**: `Dict[str, Any]`

**Example Response:**
```json
{
  "status": "healthy",
  "migration_system_available": true,
  "config_available": true
}
```

**Status Codes:**
- `200`: System healthy

### API Error Responses

All endpoints may return these error responses:

**503 Service Unavailable**
```json
{
  "detail": "Migration system not available"
}
```

**423 Locked (Read-Only Mode)**
```json
{
  "detail": "System is in read-only mode due to pending migration"
}
```

**409 Conflict**
```json
{
  "detail": "Migration already in progress"
}
```

---

## Usage Workflow

### Step-by-Step Guide for Administrators

#### Phase 1: Update Configuration

1. **Edit `config.yaml`** to change the embedding model:

```yaml
model:
  embedding_model_name: sentence-transformers/all-mpnet-base-v2  # Changed from all-MiniLM-L6-v2
  embedding_device: cpu
```

2. **Restart the application** to load new configuration

#### Phase 2: Detect Migration Need

3. **Check migration status** using the API:

```bash
curl -X GET http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

**Expected Response:**
```json
{
  "migration_needed": true,
  "read_only_mode": true,
  "current_model": "sentence-transformers/all-mpnet-base-v2",
  "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
  "message": "Migration required: 'sentence-transformers/all-MiniLM-L6-v2' -> 'sentence-transformers/all-mpnet-base-v2'. Call POST /migration/start to begin."
}
```

**Note**: The system enters **read-only mode** when migration is detected. Write operations will be blocked.

#### Phase 3: Start Migration

4. **Verify source files exist** (optional but recommended):

```bash
curl -X POST http://localhost:8000/migration/check \
  -H "X-API-Key: sk-alp-prod-secure-default" \
  -H "Content-Type: application/json"
```

5. **Start the migration** (background mode recommended):

```bash
curl -X POST http://localhost:8000/migration/start \
  -H "X-API-Key: sk-alp-prod-secure-default" \
  -H "Content-Type: application/json" \
  -d '{
    "background": true,
    "skip_backup": false
  }'
```

#### Phase 4: Monitor Progress

6. **Monitor migration progress** (poll every 30 seconds):

```bash
curl -X GET http://localhost:8000/migration/progress \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

**Progress Response:**
```json
{
  "status": "migrating",
  "current_file": "/data/documents/report_2024.pdf",
  "files_processed": 45,
  "total_files": 128,
  "progress_percent": 35.2,
  "eta_seconds": 420,
  "start_time": "2025-01-15T10:30:00",
  "failed_files_count": 0
}
```

#### Phase 5: Verify Completion

7. **Check final status** after ETA elapsed:

```bash
curl -X GET http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

**Completion Response:**
```json
{
  "migration_needed": false,
  "read_only_mode": false,
  "current_model": "sentence-transformers/all-mpnet-base-v2",
  "stored_model": "sentence-transformers/all-mpnet-base-v2",
  "last_migration": "2025-01-15T10:30:00",
  "last_status": "completed",
  "is_migrating": false,
  "message": "System is up to date"
}
```

8. **Test the system** with a sample query to verify embeddings work correctly.

#### Phase 6: Cleanup (Optional)

9. **Remove old backups** after successful migration and testing:

```bash
curl -X DELETE http://localhost:8000/migration/cleanup \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

### Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│  CONFIG UPDATE                                                │
│  • Change embedding_model_name in config.yaml               │
│  • Restart application                                        │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  DETECTION                                                    │
│  • GET /migration/status                                      │
│  • Verify migration_needed: true                              │
│  • Note: System enters read-only mode                         │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  VALIDATION (Optional)                                        │
│  • POST /migration/check                                      │
│  • Verify document count                                      │
│  • Ensure source files exist                                  │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  MIGRATION START                                              │
│  • POST /migration/start (background: true)                   │
│  • Backup created automatically                               │
│  • Re-ingestion begins in background                          │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  MONITORING                                                   │
│  • GET /migration/progress (poll every 30s)                   │
│  • Watch progress_percent and eta_seconds                   │
│  • Check for failed_files_count                               │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  VERIFICATION                                                 │
│  • GET /migration/status                                      │
│  • Verify migration_needed: false                             │
│  • Verify last_status: "completed"                          │
│  • Test with sample queries                                   │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  CLEANUP (Optional)                                           │
│  • DELETE /migration/cleanup                                  │
│  • Remove old backups after 7 days                            │
└─────────────────────────────────────────────────────────────┘
```

---

## Safety & Rollback

### Safety Features

#### 1. Source File Validation

Before migration begins, the system validates that all source files referenced in the database exist:

- **Extraction**: Reads `source_file` metadata from all documents
- **Verification**: Checks file existence on filesystem
- **Tolerance**: Warns about missing files but continues if at least one valid file exists
- **Critical Failure**: Aborts if no valid source files found

**Logged Output:**
```
INFO: Found 128 valid source files
WARNING: 5 source files are missing:
  Missing: /data/documents/old_report.pdf
  Missing: /data/documents/temp_notes.txt
  ... and 3 more
```

#### 2. Automatic Backup Creation

Every migration creates a full database backup:

- **Location**: `data/backups/migration_backup_YYYY-MM-DD_HH-MM-SS/`
- **Contents**: Complete ChromaDB database copy
- **Retention**: 7 days (configurable)
- **Integrity**: Verified before migration proceeds

#### 3. Document Count Validation

After migration, document counts are verified:

- **Tolerance**: Accepts small differences due to failed files
- **Threshold**: Configurable similarity threshold
- **Logging**: Detailed count comparison logged

#### 4. Semantic Similarity Validation

Spot-check queries ensure semantic quality:

```yaml
validation_queries:
  - "What is this document about?"
  - "List the main topics covered"
```

**Validation Process:**
1. Run queries against both old and new collections
2. Compare result similarity (configurable threshold: 85%)
3. Fail migration if similarity below threshold
4. Trigger auto-rollback if enabled

#### 5. Atomic Collection Swap

The critical swap operation is atomic:

1. New collection created with prefix `temp_migration_TIMESTAMP`
2. All documents embedded with new model
3. Old collection deleted (after backup)
4. Temp collection renamed to main name
5. Zero-downtime switch

#### 6. Automatic Rollback on Failure

If validation fails and `rollback_on_validation_fail: true`:

1. Validation fails → triggers rollback
2. Current (partial) collection removed
3. Backup restored to database path
4. State updated to `rolled_back`
5. System remains in read-only mode
6. Admin must investigate and retry

### Manual Rollback Procedure

If you need to manually rollback to a previous state:

#### When to Rollback

- Migration validation failed
- New embeddings produce poor results
- System instability after migration
- User reports accuracy issues

#### Rollback Steps

1. **Verify backup exists**:

```bash
curl -X GET http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

2. **Initiate rollback**:

```bash
curl -X POST http://localhost:8000/migration/rollback \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

3. **Verify rollback completion**:

```bash
curl -X GET http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

**Expected Response:**
```json
{
  "migration_needed": true,
  "read_only_mode": true,
  "current_model": "sentence-transformers/all-mpnet-base-v2",
  "stored_model": "sentence-transformers/all-MiniLM-L6-v2",
  "last_migration": null,
  "last_status": "rolled_back",
  "is_migrating": false,
  "message": "Migration required: 'sentence-transformers/all-MiniLM-L6-v2' -> 'sentence-transformers/all-mpnet-base-v2'. Call POST /migration/start to begin."
}
```

4. **Revert configuration** (if needed):

```yaml
model:
  embedding_model_name: sentence-transformers/all-MiniLM-L6-v2  # Revert to old model
```

5. **Clear migration state** (optional, for clean retry):

Delete `data/migration_state.json` and restart the application.

### Rollback Safety Checks

The rollback system includes multiple safety checks:

- **Backup Existence**: Verifies backup exists before attempting rollback
- **Integrity Check**: Validates backup is not corrupted
- **Lock Management**: Releases any stale locks before rollback
- **State Consistency**: Updates migration state to reflect rollback

### Failed File Recovery

Files that fail during migration are logged:

**Log Location**: `logs/migration_failed_files.log`

**Format:**
```
============================================================
Migration Failed Files - 2025-01-15 10:45:30
============================================================
/data/documents/corrupted_file.pdf
/data/documents/unsupported_format.docx
```

**Recovery Process:**
1. Review failed files log
2. Fix or remove problematic files
3. Re-run migration
4. Or manually process failed files separately

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: "Migration already in progress"

**Symptom:**
```json
{
  "success": false,
  "message": "Migration already in progress. Check /migration/status for details."
}
```

**Causes:**
- Previous migration still running
- Stale lock file from crashed migration
- Concurrent migration requests

**Solutions:**

1. **Check actual status**:
```bash
curl -X GET http://localhost:8000/migration/status \
  -H "X-API-Key: sk-alp-prod-secure-default"
```

2. **If stuck for >1 hour**, the lock is stale and will auto-clear

3. **Force unlock** (if you know migration is not running):
```bash
# Remove lock file manually
rm data/migration.lock
```

4. **Restart application** to clear in-memory state

---

#### Issue 2: "No valid source files found"

**Symptom:**
```
ERROR: No valid source files found. Cannot migrate without source documents.
```

**Causes:**
- Source documents moved or deleted
- `source_file` metadata missing from documents
- Documents ingested without proper metadata

**Solutions:**

1. **Verify source files exist**:
```bash
# Check if files in data/new_books/ exist
ls -la data/new_books/
```

2. **Check database metadata**:
```python
# Script to check metadata
from src.ingest import ChromaDBManager
manager = ChromaDBManager(config)
docs = manager.collection.get(include=["metadatas"])
for meta in docs["metadatas"]:
    print(meta.get("source_file", "NO SOURCE"))
```

3. **Restore source files** from backup if accidentally deleted

4. **Last resort**: Manual re-ingestion from scratch (loses history)

---

#### Issue 3: Migration Validation Fails

**Symptom:**
```json
{
  "success": false,
  "message": "Migration failed validation and was rolled back",
  "validation_passed": false
}
```

**Causes:**
- New embedding model produces different results
- Validation queries too specific
- Similarity threshold too strict

**Solutions:**

1. **Adjust validation threshold**:
```yaml
migration:
  validation_similarity_threshold: 0.75  # Lower from 0.85
```

2. **Update validation queries** to be more generic:
```yaml
migration:
  validation_queries:
    - "What is this document about?"
    - "Summarize the content"
```

3. **Disable auto-rollback** to inspect results:
```yaml
migration:
  rollback_on_validation_fail: false
```

4. **Manually test** the new embeddings before deciding on rollback

---

#### Issue 4: High Memory Usage During Migration

**Symptom:**
- System becomes slow during migration
- Out of memory errors
- GPU memory exhausted

**Solutions:**

1. **Reduce batch size**:
```yaml
migration:
  batch_size: 25  # Lower from 50
```

2. **Increase memory cleanup frequency**:
```yaml
migration:
  memory_cleanup_interval_files: 25  # More frequent GC
```

3. **Use CPU instead of GPU** for migration:
```yaml
model:
  embedding_device: cpu  # Use CPU for migration
```

4. **Monitor system resources** and schedule migration during low-usage periods

---

#### Issue 5: Migration Too Slow

**Symptom:**
- Migration ETA is hours or days
- Progress updates infrequent

**Causes:**
- Large number of documents
- Slow embedding model
- Network storage latency
- CPU instead of GPU

**Solutions:**

1. **Use GPU for embeddings**:
```yaml
model:
  embedding_device: cuda  # If GPU available
```

2. **Increase batch size** (if memory allows):
```yaml
migration:
  batch_size: 100  # Increase from 50
```

3. **Schedule during off-hours** when system is idle

4. **Consider model selection**: Some models are faster than others

---

#### Issue 6: Rollback Fails - No Backup Found

**Symptom:**
```json
{
  "success": false,
  "message": "No migration backups found. Cannot rollback."
}
```

**Causes:**
- Backup was deleted or never created
- Backup retention period expired
- Backup path changed in config

**Solutions:**

1. **Verify backup exists**:
```bash
ls -la data/backups/
```

2. **Check backup retention** hasn't expired:
```yaml
migration:
  backup_retention_hours: 168  # 7 days
```

3. **Restore from external backup** if available

4. **Re-ingest from source files** (if no backup available)

---

#### Issue 7: Read-Only Mode Won't Clear

**Symptom:**
System stays in read-only mode after migration completion.

**Causes:**
- Migration state not updated
- Partial migration failure
- Manual intervention required

**Solutions:**

1. **Force clear migration needed**:
```python
from src.migration import MigrationManager
manager = MigrationManager()
manager.state_manager.clear_migration_needed()
```

2. **Delete state file** and restart:
```bash
rm data/migration_state.json
# Restart application
```

3. **Verify migration actually completed** before clearing read-only mode

---

#### Issue 8: Failed Files Not Reprocessing

**Symptom:**
Same files fail on every migration attempt.

**Causes:**
- Corrupted files
- Unsupported formats
- Permission issues

**Solutions:**

1. **Check failed files log**:
```bash
cat logs/migration_failed_files.log
```

2. **Verify file integrity**:
```bash
file /data/documents/problematic.pdf
pdfinfo /data/documents/problematic.pdf
```

3. **Fix or remove problematic files**

4. **Continue with partial migration** (system handles failures gracefully)

---

### Debug Mode

Enable detailed logging for troubleshooting:

```yaml
logging:
  log_level: DEBUG  # Change from INFO
```

**Watch logs during migration:**
```bash
tail -f logs/alp.log | grep -i migration
```

### Emergency Procedures

#### Complete Migration Reset

If migration is completely stuck:

1. **Stop the application**
2. **Remove migration state**:
   ```bash
   rm data/migration_state.json
   rm data/migration.lock
   ```
3. **Clear temp collections** (if any):
   ```bash
   rm -rf data/chroma_db/temp_migration_*
   ```
4. **Restore from backup** (if needed):
   ```bash
   rm -rf data/chroma_db/
   cp -r data/backups/migration_backup_YYYY-MM-DD_HH-MM-SS/ data/chroma_db/
   ```
5. **Restart application**

#### Contact Information

For critical issues not covered by this guide:

- **Check logs**: `logs/alp.log` and `logs/migration_failed_files.log`
- **Review state**: `data/migration_state.json`
- **System status**: Use `/migration/health` endpoint

---

## Summary

The Phoenix Migration System provides a robust, production-ready solution for managing embedding model changes. Key takeaways:

- **Always backup**: Automatic backups protect against data loss
- **Monitor progress**: Real-time progress tracking keeps you informed
- **Validate results**: Built-in validation ensures quality
- **Rollback ready**: One-click rollback for disaster recovery
- **Semi-automatic**: Detection is automatic, execution requires approval

For additional support, refer to the API documentation or contact your system administrator.
