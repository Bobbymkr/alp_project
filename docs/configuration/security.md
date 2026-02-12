# Security Configuration Guide

This document explains all security settings and best practices for ALP.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers, System Administrators
**Related Documents:** [Environment Variables](environment-variables.md), [Performance](performance.md)

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication System](#authentication-system)
3. [API Key Management](#api-key-management)
4. [Backup Encryption](#backup-encryption)
5. [Audit Logging](#audit-logging)
6. [Security Checklist](#security-checklist)
7. [Troubleshooting](#troubleshooting)

---

## Overview

ALP has several security features:

- Password authentication
- API key authentication
- Backup encryption
- Rate limiting
- Audit logging
- Account lockout

All security settings are in config.yaml and environment variables.

---

## Authentication System

ALP uses two types of authentication:

1. **Password authentication** - For CLI access
2. **API key authentication** - For API access

### Password Requirements

Default password requirements:

| Requirement | Default | Config Path |
|-------------|---------|-------------|
| Minimum length | 8 | security.min_password_length |
| Require uppercase | true | security.require_uppercase |
| Require lowercase | true | security.require_lowercase |
| Require digit | true | security.require_digit |
| Require special char | false | security.require_special |

**Example configuration:**

```yaml
security:
  min_password_length: 12
  require_uppercase: true
  require_lowercase: true
  require_digit: true
  require_special: true
```

### Password Storage

Passwords are stored using bcrypt hashing.

```python
import bcrypt

# Hash password
password = b"user-password"
salt = bcrypt.gensalt()
hashed = bcrypt.hashpw(password, salt)

# Verify password
if bcrypt.checkpw(password, hashed):
    print("Password is correct")
```

Password hash file location: data/.password_hash

### Login Rate Limiting

After failed login attempts, the account is locked.

| Setting | Default | Config Path |
|---------|---------|-------------|
| Max attempts | 3 | security.max_login_attempts |
| Lockout duration | 300s | security.lockout_duration_seconds |

**Example configuration:**

```yaml
security:
  max_login_attempts: 3
  lockout_duration_seconds: 600  # 10 minutes
```

### Disabling Authentication

**Warning:** Only for development.

```yaml
security:
  require_authentication: false
```

Or via environment variable:

```bash
export ALP_REQUIRE_AUTH=false
```

---

## API Key Management

API keys are used for REST API access.

### Generating API Keys

**Method 1: Using Python**

```bash
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
```

Output example:
```
sk-alp-U91Fidz0dZ1UPYC2AYirXJ2QFUOhPWNlxR9LUBltkkQ
```

**Method 2: Using ALP CLI**

```bash
alp generate-api-key
```

### Configuring API Keys

**Option 1: Environment variable**

```bash
export ALP_API_KEY=sk-alp-your-key-here
```

**Option 2: config.yaml**

```yaml
api:
  api_key: sk-alp-your-key-here
```

### API Key Security

**Best practices:**

1. Use long random keys (32+ characters)
2. Store keys in environment variables
3. Never commit keys to version control
4. Rotate keys regularly
5. Use different keys for dev and production

**Wrong (do not do):**

```python
# Bad: Key in source code
api_key = "sk-alp-U91Fidz0dZ1UPYC2AYirXJ2QFUOhPWNlxR9LUBltkkQ"
```

**Right (do this):**

```bash
# Good: Key in environment variable
export ALP_API_KEY=sk-alp-your-key-here
```

```yaml
# config.yaml - add in .gitignore
# api_key loaded from environment
api:
  api_key: ${ALP_API_KEY}
```

### API Key Rotation

To rotate an API key:

1. Generate a new key
2. Update configuration
3. Test API access
4. Remove old key

```bash
# Generate new key
python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"

# Update environment
export ALP_API_KEY=new-key-here

# Test access
curl -H "X-API-Key: new-key-here" http://localhost:8000/status
```

### Rate Limiting

API requests are rate limited.

| Endpoint | Limit |
|----------|-------|
| /chat | 100 requests/minute |
| /chat/batch | 20 requests/minute |
| /ingest | 10 requests/minute |
| Other | 100 requests/minute |

**Configuration:**

```yaml
api:
  rate_limit: 100  # requests per minute
```

---

## Backup Encryption

All backups are encrypted by default.

### How Encryption Works

1. When backup is created
2. Data is compressed
3. Encryption key is derived from ALP_SECRET_KEY
4. Data is encrypted using AES-256
5. Encrypted file is saved

### Enabling Backup Encryption

Default: Enabled

```yaml
security:
  backup_encryption_enabled: true
```

To disable (not recommended):

```bash
export ALP_BACKUP_ENCRYPTION=false
```

### Backup File Format

Encrypted backup files:

- Extension: .backup.enc
- Location: data/backups/
- Format: AES-256-CBC

Example:
```
backup_2025_02_12_14_30_00.backup.enc
```

### Restoring Encrypted Backup

```python
from src.security import SecurityManager

security = SecurityManager(config, logger)

# Restore from encrypted backup
success = security.restore_backup(
    "data/backups/backup_2025_02_12_14_30_00.backup.enc",
    "data/chroma_db"
)

if success:
    print("Backup restored successfully")
else:
    print("Restore failed")
```

**Important:** You need the same ALP_SECRET_KEY that was used to create the backup.

### Encryption Key Management

The encryption key is derived from ALP_SECRET_KEY.

**Best practices:**

1. Store ALP_SECRET_KEY securely
2. Never lose ALP_SECRET_KEY
3. Use different keys for different environments
4. Back up the key separately from data

```bash
# Generate strong secret key
python -c "import secrets; print(secrets.token_hex(32))"

# Save to secure location
echo "your-secret-key" > ~/.alp_secret

# Set environment variable
export ALP_SECRET_KEY=$(cat ~/.alp_secret)
```

---

## Audit Logging

All security events are logged.

### Log File Location

Default: logs/security_audit.log

### Logged Events

| Event | Description |
|-------|-------------|
| LOGIN_SUCCESS | Successful login |
| LOGIN_FAILED | Failed login attempt |
| LOGOUT | User logged out |
| API_ACCESS | API request made |
| API_KEY_USED | API key used |
| BACKUP_CREATED | Backup created |
| BACKUP_RESTORED | Backup restored |
| CONFIG_CHANGED | Configuration changed |
| PASSWORD_CHANGED | Password changed |
| LOCKOUT | Account locked out |

### Log Format

```
2025-02-12 14:30:00 - AUTH - LOGIN_SUCCESS - user:admin - ip:127.0.0.1
2025-02-12 14:30:15 - AUTH - LOGIN_FAILED - user:admin - ip:127.0.0.1 - attempts:1
2025-02-12 14:30:20 - AUTH - LOCKOUT - user:admin - ip:127.0.0.1 - duration:300
```

### Log Fields

| Field | Description |
|-------|-------------|
| timestamp | Date and time of event |
| module | Component (AUTH, API, BACKUP, etc.) |
| event | Event type |
| user | Username (if applicable) |
| ip | IP address |
| details | Additional information |

### Viewing Logs

```bash
# View all security logs
cat logs/security_audit.log

# View recent logs
tail -50 logs/security_audit.log

# Search for failed logins
grep "LOGIN_FAILED" logs/security_audit.log

# Search for specific user
grep "user:admin" logs/security_audit.log

# Search by date
grep "2025-02-12" logs/security_audit.log
```

### Log Retention

Configure log retention:

```yaml
logs:
  max_file_size_mb: 500
  archive_folder: logs/archive
```

When log exceeds max size:
1. Current log is archived
2. New log file is created
3. Old logs are stored in archive folder

---

## Security Checklist

Use this checklist for production deployment.

### Before Deployment

- [ ] Generate strong API key
- [ ] Generate strong secret key
- [ ] Enable backup encryption
- [ ] Set require_authentication to true
- [ ] Configure password requirements
- [ ] Set up audit logging
- [ ] Configure rate limiting
- [ ] Change default ports (if needed)

### Configuration Check

```yaml
security:
  require_authentication: true
  backup_encryption_enabled: true
  max_login_attempts: 3
  lockout_duration_seconds: 300
  min_password_length: 12
  require_uppercase: true
  require_lowercase: true
  require_digit: true
  require_special: true
```

### Network Security

1. Use firewall
2. Only open necessary ports
3. Use HTTPS for API access
4. Limit API access to trusted IPs

```bash
# Allow only localhost
iptables -A INPUT -p tcp --dport 8000 -s 127.0.0.1 -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -j DROP
```

### Regular Maintenance

- [ ] Review audit logs weekly
- [ ] Rotate API keys monthly
- [ ] Test backup restoration quarterly
- [ ] Update security settings as needed

### Monitoring

Set up alerts for:

- Multiple failed login attempts
- Unusual API access patterns
- Backup failures
- Configuration changes

---

## Troubleshooting

### Issue: Cannot Log In

**Problem:** Login fails with correct password.

**Solutions:**

1. Check if account is locked:
```bash
tail -20 logs/security_audit.log | grep LOCKOUT
```

2. Wait for lockout to expire (default 5 minutes)

3. Reset password if needed:
```bash
alp reset-password
```

### Issue: API Returns 401

**Problem:** API returns 401 Unauthorized.

**Solutions:**

1. Check API key is set:
```bash
echo $ALP_API_KEY
```

2. Check key format (must start with sk-alp-):
```bash
echo $ALP_API_KEY | head -c 8
```

3. Verify key in config matches environment:
```bash
# config.yaml
cat config.yaml | grep api_key

# environment
echo $ALP_API_KEY
```

### Issue: Backup Restore Fails

**Problem:** Cannot restore encrypted backup.

**Solutions:**

1. Check ALP_SECRET_KEY is set:
```bash
echo $ALP_SECRET_KEY
```

2. Verify key is the same as when backup was created:
```bash
# If you saved the key
cat ~/.alp_secret
```

3. Check backup file is not corrupted:
```bash
ls -la data/backups/
file data/backups/backup_file.backup.enc
```

### Issue: Too Many Failed Logins

**Problem:** Account locked out frequently.

**Solutions:**

1. Increase max attempts:
```yaml
security:
  max_login_attempts: 5
```

2. Increase lockout duration:
```yaml
security:
  lockout_duration_seconds: 600
```

3. Check for automated attacks:
```bash
grep "LOGIN_FAILED" logs/security_audit.log | tail -100
```

### Issue: Audit Log Not Created

**Problem:** Security events not logged.

**Solutions:**

1. Check log file location:
```yaml
security:
  audit_log_file: logs/security_audit.log
```

2. Check directory exists:
```bash
mkdir -p logs
```

3. Check file permissions:
```bash
chmod 644 logs/security_audit.log
```

### Issue: Rate Limiting Too Strict

**Problem:** Too many requests blocked.

**Solutions:**

1. Increase rate limit:
```yaml
api:
  rate_limit: 200
```

2. Use batch endpoint for multiple requests:
```
POST /chat/batch
```

3. Add delays between requests:
```python
import time

for query in queries:
    response = requests.post(url, json={"query": query})
    time.sleep(1)  # Wait 1 second between requests
```

### Issue: Password Requirements Not Enforced

**Problem:** Weak passwords are accepted.

**Solutions:**

1. Check configuration is correct:
```yaml
security:
  min_password_length: 12
  require_uppercase: true
  require_lowercase: true
  require_digit: true
```

2. Restart ALP after config change:
```bash
# Stop ALP
# Edit config.yaml
# Start ALP
```

3. Verify password validation is loaded:
```bash
python -c "from src.security import SecurityManager; print('OK')"
```

---

## Version Notes

| Version | Date | Changes |
|---------|------|---------|
| 4.0.0 | Feb 2025 | Added backup encryption. Improved audit logging. |
| 3.0.0 | Jan 2025 | Added rate limiting. Added API key management. |
| 2.0.0 | Dec 2024 | Added password requirements. Added lockout. |
| 1.0.0 | Nov 2024 | Initial security features. |

---

## Related Documents

- [Environment Variables](environment-variables.md) - All environment variables
- [Performance Tuning](performance.md) - Performance settings
- [Backend Architecture](architecture.md) - System overview
- [Deployment Guide](../deployment/server.md) - Server deployment
