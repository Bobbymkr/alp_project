# Backup and Restore Guide

This document explains how to backup and restore ALP data.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** All Users
**Related Documents:** [Security](security.md), [Workflows](batch-processing.md)

---

## Table of Contents

1. [Why Backup is Important](#why-backup-is-important)
2. [Create Backup](#create-backup)
3. [Restore from Backup](#restore-from-backup)
4. [Backup Encryption](#backup-encryption)
5. [Retention Policy](#retention-policy)
6. [Troubleshooting](#troubleshooting)

---

## Why Backup is Important

Backups protect against:
- Data loss from hardware failure
- Accidental deletion
- Corruption from software bugs
- Ransomware attacks

**Recommendation:** Create backups regularly. Test restore process quarterly.

---

## Create Backup

### Method 1: Using CLI

```bash
# Run ALP
python main.py

# Select option 4: Create Backup
```

### Method 2: Using API

```bash
curl -X POST "http://localhost:8000/backup" \
  -H "X-API-Key: sk-alp-your-key-here"
```

### Method 3: Using Python

```python
import requests

def create_backup(api_key, base_url="http://localhost:8000"):
    """
    Create a backup.
    """
    url = f"{base_url}/backup"
    headers = {"X-API-Key": api_key}

    response = requests.post(url, headers=headers)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = create_backup(api_key)

if result["status"] == "success":
    print(f"Backup saved to: {result['file_path']}")
else:
    print(f"Backup failed: {result['error']}")
```

### Method 4: Using JavaScript

```javascript
async function createBackup(apiKey, baseUrl = "http://localhost:8000") {
    const url = `${baseUrl}/backup`;
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-API-Key": apiKey
        }
    });
    return await response.json();
}

// Usage
const apiKey = "sk-alp-your-key-here";
const result = await createBackup(apiKey);
console.log(`Backup: ${result.file_path}`);
```

### Method 5: Manual Backup

```bash
# Stop ALP
pkill -f alp

# Copy database directory
cp -r data/chroma_db data/chroma_db_backup_$(date +%Y%m%d_%H%M%S)

# Start ALP
python main.py
```

### Backup File Location

Default location: data/backups/

File naming: chroma_db_backup_YYYY_MM_DD_HH_MM_SS.zip

Example:
```
data/backups/chroma_db_backup_2025_02_12_14_30_00.zip
```

---

## Restore from Backup

### Method 1: Using CLI

```bash
# Run ALP
python main.py

# Select option 5: Restore Backup
# Follow prompts
```

### Method 2: Using API

```bash
curl -X POST "http://localhost:8000/restore" \
  -H "X-API-Key: sk-alp-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"backup_path": "data/backups/chroma_db_backup_2025_02_12.zip"}'
```

### Method 3: Using Python

```python
import requests

def restore_backup(backup_path, api_key, base_url="http://localhost:8000"):
    """
    Restore from backup.
    """
    url = f"{base_url}/restore"
    headers = {"X-API-Key": api_key}
    data = {"backup_path": backup_path}

    response = requests.post(url, headers=headers, json=data)
    return response.json()

# Usage
api_key = "sk-alp-your-key-here"
result = restore_backup("data/backups/backup_file.zip", api_key)

if result["status"] == "success":
    print("Restore completed successfully")
else:
    print(f"Restore failed: {result['error']}")
```

### Method 4: Manual Restore

```bash
# Stop ALP
pkill -f alp

# Backup current database
mv data/chroma_db data/chroma_db_old

# Restore from backup
unzip data/backups/chroma_db_backup_2025_02_12.zip -d data/

# Verify
ls -la data/chroma_db/

# Start ALP
python main.py
```

### Verify Restore

After restore, verify data:

```bash
# Check document count
curl http://localhost:8000/status | grep document_count

# Or check in CLI
python main.py
# Select option 3: Chat
# Ask: "What documents do you have?"
```

---

## Backup Encryption

All backups are encrypted by default.

### How Encryption Works

1. Backup is compressed
2. AES-256 encryption is applied
3. Key is derived from ALP_SECRET_KEY
4. Encrypted file is saved

### Enable Encryption

Default: Enabled

```yaml
security:
  backup_encryption_enabled: true
```

### Disable Encryption (Not Recommended)

```yaml
security:
  backup_encryption_enabled: false
```

**Warning:** Unencrypted backups are insecure.

### Important: Encryption Key

To restore an encrypted backup, you need the same ALP_SECRET_KEY.

```bash
# Check if key is set
echo $ALP_SECRET_KEY

# If not set, restore fails
export ALP_SECRET_KEY=your-32-char-key
```

---

## Retention Policy

### Default Settings

```yaml
backup:
  auto_backup_enabled: true
  backup_frequency_days: 7
  max_backup_count: 5
  compression_enabled: true
```

| Setting | Value | Description |
|---------|-------|-------------|
| auto_backup_enabled | true | Auto create backups |
| backup_frequency_days | 7 | Days between backups |
| max_backup_count | 5 | Maximum backups to keep |
| compression_enabled | true | Compress backups |

### Changing Settings

```yaml
backup:
  auto_backup_enabled: true
  backup_frequency_days: 1  # Daily backups
  max_backup_count: 10      # Keep 10 backups
  compression_enabled: true
```

### Manual Cleanup

Remove old backups:

```bash
# List backups
ls -la data/backups/

# Remove old backups
rm data/backups/chroma_db_backup_2025_01_01.zip
```

### Automatic Cleanup

ALP automatically removes old backups when max_backup_count is reached.

```python
from src.security import SecurityManager

security = SecurityManager(config, logger)

# Cleanup old backups
removed = security.cleanup_old_backups(max_backups=5)
print(f"Removed {removed} old backups")
```

---

## Troubleshooting

### Issue: Backup Fails

**Problem:** Backup creation fails.

**Solutions:**

1. Check disk space:
```bash
df -h
```

2. Check directory exists:
```bash
mkdir -p data/backups
```

3. Check permissions:
```bash
chmod 755 data/backups
```

4. Check ALP_SECRET_KEY is set:
```bash
echo $ALP_SECRET_KEY
```

### Issue: Restore Fails

**Problem:** Cannot restore from backup.

**Solutions:**

1. Check backup file exists:
```bash
ls -la data/backups/backup_file.zip
```

2. Check backup is not corrupted:
```bash
file data/backups/backup_file.zip
```

3. Check ALP_SECRET_KEY matches original:
```bash
echo $ALP_SECRET_KEY
```

4. Check database directory:
```bash
rm -rf data/chroma_db  # Remove corrupted database
```

### Issue: Encrypted Backup Cannot Restore

**Problem:** Encrypted backup restore fails.

**Solutions:**

1. Verify ALP_SECRET_KEY:
```bash
echo $ALP_SECRET_KEY
```

2. If key was lost, you cannot restore encrypted backups.

3. Future: Store ALP_SECRET_KEY securely.

### Issue: No Disk Space

**Problem:** Disk is full.

**Solutions:**

1. Remove old backups:
```bash
rm data/backups/*.zip
```

2. Remove old logs:
```bash
rm logs/archive/*.zip
```

3. Clean up temporary files:
```bash
rm -rf data/temp_audio/
rm -rf data/temp_video/
```

4. Add more storage.

### Issue: Backup Size Too Large

**Problem:** Backups are large.

**Solutions:**

1. Enable compression:
```yaml
backup:
  compression_enabled: true
```

2. Reduce max_backup_count:
```yaml
backup:
  max_backup_count: 3
```

3. Clean up before backup:
```bash
rm data/temp_audio/*
rm data/temp_video/*
```

---

## Related Documents

- [Security](security.md) - Backup encryption details
- [Environment Variables](environment-variables.md) - ALP_SECRET_KEY
- [Deployment](../deployment/server.md) - Server deployment
