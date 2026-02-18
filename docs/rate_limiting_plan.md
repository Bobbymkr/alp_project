# Rate Limiting Enhancement Plan

## Overview

Enhance rate limiting with per-user tier support and improved visibility through response headers.

## Current State

### Existing Implementation

| Component | Location | Details |
|-----------|----------|---------|
| RateLimitMonitor | `api/security.py:315-394` | In-memory rate tracking |
| SlowAPI integration | `api/app.py:127-158` | FastAPI rate limiting |
| Default limits | `api/security.py:332-337` | Per-endpoint limits |

### Current Limits

| Endpoint | Limit |
|----------|-------|
| /chat | 30/minute |
| /ingest | 5/minute |
| /upload | 10/minute |
| /backup | 3/minute |
| Default | 100/minute |

## Proposed Enhancements

### 1. User Tier System

```python
from enum import Enum
from dataclasses import dataclass

class UserTier(Enum):
    FREE = "free"
    PREMIUM = "premium"
    ADMIN = "admin"

@dataclass
class TierLimits:
    chat_limit: int
    batch_limit: int
    ingest_limit: int
    upload_limit: int
    backup_limit: int

TIER_LIMITS = {
    UserTier.FREE: TierLimits(
        chat_limit=30,
        batch_limit=5,
        ingest_limit=3,
        upload_limit=5,
        backup_limit=1,
    ),
    UserTier.PREMIUM: TierLimits(
        chat_limit=100,
        batch_limit=20,
        ingest_limit=10,
        upload_limit=20,
        backup_limit=5,
    ),
    UserTier.ADMIN: TierLimits(
        chat_limit=-1,  # Unlimited
        batch_limit=-1,
        ingest_limit=-1,
        upload_limit=-1,
        backup_limit=-1,
    ),
}
```

### 2. Enhanced RateLimitMonitor

```python
import time
from typing import Dict, List, Tuple, Optional, Any

class RateLimitMonitor:
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        api_config = self.config.get("api", {})
        
        rate_config = api_config.get("rate_limiting", {})
        self.enabled = rate_config.get("enabled", True)
        self.window_seconds = 60
        
        self.tier_limits = self._load_tier_limits(rate_config)
        self.requests: Dict[str, Dict[str, List[float]]] = {}
    
    def _load_tier_limits(self, rate_config: dict) -> Dict[str, Dict[str, int]]:
        return {
            "free": {
                "/chat": rate_config.get("free_chat_limit", 30),
                "/chat/batch": rate_config.get("free_batch_limit", 5),
                "/ingest": rate_config.get("free_ingest_limit", 3),
                "/ingest_media": rate_config.get("free_ingest_limit", 3),
                "/upload": rate_config.get("free_upload_limit", 5),
                "/backup": rate_config.get("free_backup_limit", 1),
            },
            "premium": {
                "/chat": rate_config.get("premium_chat_limit", 100),
                "/chat/batch": rate_config.get("premium_batch_limit", 20),
                "/ingest": rate_config.get("premium_ingest_limit", 10),
                "/ingest_media": rate_config.get("premium_ingest_limit", 10),
                "/upload": rate_config.get("premium_upload_limit", 20),
                "/backup": rate_config.get("premium_backup_limit", 5),
            },
            "admin": {
                "/chat": -1,
                "/chat/batch": -1,
                "/ingest": -1,
                "/ingest_media": -1,
                "/upload": -1,
                "/backup": -1,
            },
        }
    
    def is_allowed(
        self, 
        user_id: str, 
        endpoint: str, 
        tier: str = "free"
    ) -> Tuple[bool, Optional[int], Dict[str, int]]:
        if not self.enabled:
            return (True, None, {})
        
        tier_limits = self.tier_limits.get(tier, self.tier_limits["free"])
        limit = tier_limits.get(endpoint, tier_limits.get("/chat", 30))
        
        if limit == -1:
            return (True, None, {"limit": -1, "remaining": -1, "reset": 0})
        
        now = time.time()
        cutoff = now - self.window_seconds
        
        if user_id not in self.requests:
            self.requests[user_id] = {}
        if endpoint not in self.requests[user_id]:
            self.requests[user_id][endpoint] = []
        
        self.requests[user_id][endpoint] = [
            t for t in self.requests[user_id][endpoint] if t > cutoff
        ]
        
        current_count = len(self.requests[user_id][endpoint])
        remaining = max(0, limit - current_count)
        reset_time = int(now + self.window_seconds)
        
        if current_count >= limit:
            oldest = min(self.requests[user_id][endpoint])
            retry_after = int(oldest + self.window_seconds - now) + 1
            return (
                False, 
                retry_after, 
                {"limit": limit, "remaining": 0, "reset": reset_time}
            )
        
        self.requests[user_id][endpoint].append(now)
        
        return (
            True, 
            None, 
            {"limit": limit, "remaining": remaining - 1, "reset": reset_time}
        )
    
    def get_user_usage(self, user_id: str) -> Dict[str, int]:
        now = time.time()
        cutoff = now - self.window_seconds
        
        usage = {}
        if user_id in self.requests:
            for endpoint, timestamps in self.requests[user_id].items():
                recent = [t for t in timestamps if t > cutoff]
                usage[endpoint] = len(recent)
        
        return usage
```

### 3. Rate Limit Headers Middleware

```python
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable

class RateLimitHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, 
        request: Request, 
        call_next: Callable
    ) -> Response:
        response = await call_next(request)
        
        if hasattr(request.state, 'rate_limit_info'):
            info = request.state.rate_limit_info
            
            if info.get('limit', 0) > 0:
                response.headers['X-RateLimit-Limit'] = str(info['limit'])
                response.headers['X-RateLimit-Remaining'] = str(info['remaining'])
                response.headers['X-RateLimit-Reset'] = str(info['reset'])
        
        return response
```

### 4. User Tier Detection

```python
import os
from typing import Optional

def get_user_tier(user_id: str, api_key: str) -> str:
    admin_keys = os.environ.get("ALP_ADMIN_API_KEYS", "").split(",")
    if api_key in admin_keys:
        return "admin"
    
    premium_keys = os.environ.get("ALP_PREMIUM_API_KEYS", "").split(",")
    if api_key in premium_keys:
        return "premium"
    
    return "free"
```

### 5. Configuration

```yaml
api:
  rate_limiting:
    enabled: true
    window_seconds: 60
    
    tiers:
      free:
        chat: 30
        batch: 5
        ingest: 3
        upload: 5
        backup: 1
      
      premium:
        chat: 100
        batch: 20
        ingest: 10
        upload: 20
        backup: 5
      
      admin:
        unlimited: true
    
    headers:
      enabled: true
```

## API Response Examples

### Successful Request

```
HTTP/1.1 200 OK
X-RateLimit-Limit: 30
X-RateLimit-Remaining: 25
X-RateLimit-Reset: 1708123456
Content-Type: application/json

{
    "question": "What is machine learning?",
    "answer": "Machine learning is..."
}
```

### Rate Limited Request

```
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 30
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1708123456
Retry-After: 45
Content-Type: application/json

{
    "error": {
        "code": "RATE_LIMIT_EXCEEDED",
        "message": "Rate limit exceeded. Please retry after 45 seconds.",
        "details": {
            "limit": 30,
            "window": "minute",
            "retry_after": 45
        }
    }
}
```

## Implementation Steps

### Step 1: Create User Tier Module

1. Create `api/core/user_tiers.py`
2. Define `UserTier` enum and tier limits

### Step 2: Enhance RateLimitMonitor

1. Update `api/security.py` with per-user tracking
2. Add tier support to `is_allowed` method

### Step 3: Create Middleware

1. Create `api/middleware/rate_limit.py`
2. Add to app middleware stack

### Step 4: Update Config

1. Add tier configuration to `config.yaml`

### Step 5: Update Endpoints

1. Pass user tier to rate limiter
2. Add rate limit headers to responses

## Testing Checklist

- [ ] Free tier limits enforced
- [ ] Premium tier limits higher
- [ ] Admin unlimited access
- [ ] Rate limit headers present
- [ ] Retry-After header correct
- [ ] Usage tracking accurate
- [ ] Window reset works
