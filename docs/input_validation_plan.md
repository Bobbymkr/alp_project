# Input Validation Enhancement Plan

## Overview

This plan defines comprehensive input validation for ALP API endpoints to prevent:
- DoS attacks via large payloads
- Injection attacks (XSS, path traversal)
- Malicious file uploads
- Server-side request forgery (SSRF)

## Validation Infrastructure

### Existing Components

| Component | Location | Purpose |
|-----------|----------|---------|
| Pydantic models | `api/app.py` | Request/response validation |
| Settings validation | `api/settings_validation.py` | Type, range, enum validation |
| File validation | `src/core/file_utils.py` | PDF validation, filename sanitization |
| Rate limiting | `api/security.py` | Request rate limiting |

### New Components Required

| Component | Location | Purpose |
|-----------|----------|---------|
| Request validators | `api/validators/` | Reusable validation functions |
| Upload service | `api/services/upload_service.py` | File upload validation |
| Ingest service | `api/services/ingest_service.py` | Source validation |

## Validation Rules by Endpoint

### /chat Endpoint

**Threats:**
- Large queries causing memory exhaustion
- Injection attacks in query content
- Control character injection

**Implementation:**

```python
from pydantic import BaseModel, field_validator
import re

class ChatRequest(BaseModel):
    query: str
    
    @field_validator('query')
    @classmethod
    def validate_query(cls, v: str) -> str:
        if len(v) > 10000:
            raise ValueError('Query exceeds maximum length of 10,000 characters')
        if len(v.strip()) < 3:
            raise ValueError('Query must be at least 3 characters')
        
        dangerous_patterns = [
            '<script>', 'javascript:', 'data:text/html',
            'vbscript:', 'onload=', 'onerror='
        ]
        lower_v = v.lower()
        for pattern in dangerous_patterns:
            if pattern in lower_v:
                raise ValueError('Potentially dangerous content detected')
        
        if any(ord(c) < 32 and c not in '\n\r\t' for c in v):
            raise ValueError('Query contains invalid control characters')
        
        return v.strip()
```

**Error Response:**
```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Query exceeds maximum length of 10,000 characters",
        "field": "query"
    }
}
```

### /chat/batch Endpoint

**Threats:**
- Array size causing memory exhaustion
- Multiple large queries

**Implementation:**

```python
from typing import List
from pydantic import BaseModel, field_validator

class BatchChatRequest(BaseModel):
    queries: List[str]
    max_chunks: int = 3
    temperature: float = 0.7
    
    @field_validator('queries')
    @classmethod
    def validate_queries(cls, v: List[str]) -> List[str]:
        if len(v) > 10:
            raise ValueError('Maximum 10 queries per batch request')
        if len(v) < 1:
            raise ValueError('At least one query required')
        
        for i, query in enumerate(v):
            if len(query) > 10000:
                raise ValueError(f'Query {i+1} exceeds maximum length')
        
        return v
    
    @field_validator('max_chunks')
    @classmethod
    def validate_max_chunks(cls, v: int) -> int:
        if v < 1 or v > 10:
            raise ValueError('max_chunks must be between 1 and 10')
        return v
    
    @field_validator('temperature')
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        if v < 0.0 or v > 2.0:
            raise ValueError('temperature must be between 0.0 and 2.0')
        return v
```

### /upload Endpoint

**Threats:**
- Malicious file content
- Path traversal in filenames
- Disk exhaustion via large files
- File type spoofing

**Implementation:**

```python
import os
from fastapi import UploadFile, HTTPException
from typing import Tuple

MAX_FILE_SIZE = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {'.pdf'}
ALLOWED_MIME_TYPES = {'application/pdf'}
PDF_MAGIC_NUMBER = b'%PDF'

class UploadValidator:
    @staticmethod
    async def validate_file(file: UploadFile) -> Tuple[bool, str]:
        if not file.filename:
            return False, "No filename provided"
        
        safe_filename = UploadValidator._sanitize_filename(file.filename)
        
        ext = os.path.splitext(safe_filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return False, f"File extension '{ext}' not allowed"
        
        content = await file.read()
        await file.seek(0)
        
        if len(content) > MAX_FILE_SIZE:
            return False, f"File size exceeds maximum of 100MB"
        
        if len(content) == 0:
            return False, "Empty file not allowed"
        
        if not content.startswith(PDF_MAGIC_NUMBER):
            return False, "File is not a valid PDF"
        
        return True, ""
    
    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        filename = os.path.basename(filename)
        filename = filename.replace('\x00', '')
        
        dangerous_chars = ['../', '..\\', '<', '>', ':', '"', '|', '?', '*']
        for char in dangerous_chars:
            filename = filename.replace(char, '_')
        
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255 - len(ext)] + ext
        
        return filename
```

### /ingest_media Endpoint

**Threats:**
- SSRF via malicious URLs
- Path traversal in file paths
- Unsupported file types

**Implementation:**

```python
import os
import re
from urllib.parse import urlparse
from typing import Tuple

class SourceValidator:
    ALLOWED_SCHEMES = {'http', 'https'}
    
    YOUTUBE_PATTERNS = [
        r'^(https?://)?(www\.)?youtube\.com/watch\?v=[\w-]+',
        r'^(https?://)?(www\.)?youtu\.be/[\w-]+',
    ]
    
    AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.flac', '.ogg'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.webm'}
    PDF_EXTENSIONS = {'.pdf'}
    
    @classmethod
    def validate(cls, source: str) -> Tuple[bool, str, str]:
        if not source or not source.strip():
            return False, "Source cannot be empty", ""
        
        source = source.strip()
        
        for pattern in cls.YOUTUBE_PATTERNS:
            if re.match(pattern, source, re.IGNORECASE):
                return True, "", "youtube"
        
        if os.path.exists(source):
            return cls._validate_local_file(source)
        
        try:
            result = urlparse(source)
            if result.scheme and result.netloc:
                return cls._validate_url(source, result)
        except Exception:
            pass
        
        return False, f"Invalid source format", ""
    
    @classmethod
    def _validate_local_file(cls, path: str) -> Tuple[bool, str, str]:
        if '..' in path:
            return False, "Path traversal not allowed", ""
        
        ext = os.path.splitext(path)[1].lower()
        
        if ext in cls.AUDIO_EXTENSIONS:
            return True, "", "audio"
        if ext in cls.VIDEO_EXTENSIONS:
            return True, "", "video"
        if ext in cls.PDF_EXTENSIONS:
            return True, "", "pdf"
        
        return False, f"Unsupported file type: {ext}", ""
    
    @classmethod
    def _validate_url(cls, url: str, parsed) -> Tuple[bool, str, str]:
        if parsed.scheme.lower() not in cls.ALLOWED_SCHEMES:
            return False, f"URL scheme not allowed", ""
        
        hostname = parsed.netloc.split(':')[0]
        blocked_hosts = [
            'localhost', '127.0.0.1', '0.0.0.0',
            '192.168.', '10.', '172.16.', '172.17.', '172.18.',
            '172.19.', '172.20.', '172.21.', '172.22.', '172.23.',
            '172.24.', '172.25.', '172.26.', '172.27.', '172.28.',
            '172.29.', '172.30.', '172.31.', '::1'
        ]
        
        for blocked in blocked_hosts:
            if hostname.lower() == blocked or hostname.startswith(blocked):
                return False, "Access to internal resources not allowed", ""
        
        return True, "", "url"
```

## Implementation Steps

### Step 1: Create Validators Package

```bash
mkdir -p api/validators api/services
touch api/validators/__init__.py api/services/__init__.py
```

### Step 2: Create Validation Modules

1. `api/validators/chat.py` - Chat request validators
2. `api/validators/upload.py` - Upload validators
3. `api/services/upload_service.py` - Upload validation logic
4. `api/services/ingest_service.py` - Source validation logic

### Step 3: Update Models

Update Pydantic models in endpoints to use validators.

### Step 4: Add Tests

Create `tests/test_input_validation.py`.

## Testing Checklist

- [ ] Query length validation works
- [ ] Batch size limit enforced
- [ ] File size limit enforced
- [ ] PDF magic number checked
- [ ] Path traversal blocked
- [ ] SSRF protection works
- [ ] Error messages are helpful
