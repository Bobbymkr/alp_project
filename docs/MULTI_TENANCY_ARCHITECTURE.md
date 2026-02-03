# ALP Multi-Tenancy Architecture

## Executive Summary

This document outlines the architecture for deploying ALP in enterprise environments with multiple users, departments, or organizations (tenants). The design ensures data isolation, security, and scalability while maintaining the privacy-first, local-processing principles of ALP.

## Architecture Patterns

### Pattern 1: Single Instance, Database Per Tenant (Recommended)

**Best for**: Small-medium enterprises (10-100 tenants)

```
┌─────────────────────────────────────────────────────────────┐
│                    ALP Application                          │
│  ┌──────────────────────────────────────────────────────┐ │
│  │              FastAPI + Business Logic                 │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │ │
│  │  │  Tenant A   │  │  Tenant B   │  │  Tenant C   │    │ │
│  │  │  Middleware │  │  Middleware │  │  Middleware │    │ │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘    │ │
│  └─────────┼────────────────┼────────────────┼───────────┘ │
└────────────┼────────────────┼────────────────┼────────────┘
             │                │                │
             ▼                ▼                ▼
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │  ChromaDB    │  │  ChromaDB    │  │  ChromaDB    │
    │  Tenant A    │  │  Tenant B    │  │  Tenant C    │
    └──────────────┘  └──────────────┘  └──────────────┘
             │                │                │
             ▼                ▼                ▼
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │  File Store  │  │  File Store  │  │  File Store  │
    │  /data/a/    │  │  /data/b/    │  │  /data/c/    │
    └──────────────┘  └──────────────┘  └──────────────┘
```

**Pros:**
- Simple deployment
- True data isolation
- Easy backup per tenant
- Cost-effective

**Cons:**
- Shared compute resources
- Single point of failure
- Limited horizontal scaling

### Pattern 2: Container Per Tenant (Kubernetes)

**Best for**: Large enterprises, SaaS providers (100+ tenants)

```
┌──────────────────────────────────────────────────────────────┐
│                      Kubernetes Cluster                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │   Pod A     │  │   Pod B     │  │   Pod C     │            │
│  │  ┌───────┐  │  │  ┌───────┐  │  │  ┌───────┐  │            │
│  │  │  ALP  │  │  │  │  ALP  │  │  │  │  ALP  │  │            │
│  │  │ App   │  │  │  │ App   │  │  │  │ App   │  │            │
│  │  └───┬───┘  │  │  └───┬───┘  │  │  └───┬───┘  │            │
│  │      │      │  │      │      │  │      │      │            │
│  │  ┌───┴───┐  │  │  ┌───┴───┐  │  │  ┌───┴───┐  │            │
│  │  │Chroma │  │  │  │Chroma │  │  │  │Chroma │  │            │
│  │  │ Side  │  │  │  │ Side  │  │  │  │ Side  │  │            │
│  │  │ Car   │  │  │  │ Car   │  │  │  │ Car   │  │            │
│  │  └───────┘  │  │  └───────┘  │  │  └───────┘  │            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
│         │                │                │                    │
│         └────────────────┴────────────────┘                    │
│                          │                                   │
│                   ┌──────┴──────┐                            │
│                   │  Load Balancer│                            │
│                   └─────────────┘                            │
└──────────────────────────────────────────────────────────────┘
```

**Pros:**
- Perfect isolation
- Independent scaling
- Fault isolation
- Resource limits per tenant

**Cons:**
- Higher resource overhead
- More complex management
- Higher cost

### Pattern 3: Shared Database with Row-Level Security

**Best for**: Small teams, cost-sensitive deployments

```
┌─────────────────────────────────────────────────────────────┐
│                    ALP Application                          │
│                     (Single Instance)                      │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  FastAPI + Tenant Context Middleware                  │ │
│  └──────────────────────┬───────────────────────────────┘ │
└─────────────────────────┼─────────────────────────────────┘
                          │
                          ▼
                  ┌───────────────┐
                  │   ChromaDB    │
                  │  (Shared)     │
                  │               │
                  │ Collection A  │
                  │ Collection B  │
                  │ Collection C  │
                  └───────────────┘
                          │
                          ▼
                  ┌───────────────┐
                  │  File Store   │
                  │  (Shared)     │
                  │  /data/       │
                  │               │
                  │  tenant_a/    │
                  │  tenant_b/    │
                  │  tenant_c/    │
                  └───────────────┘
```

**Pros:**
- Most cost-effective
- Simplest to manage
- Lower resource usage

**Cons:**
- Risk of data leakage (mitigated by middleware)
- Harder to backup individual tenants
- Shared resource contention

## Implementation Guide

### Step 1: Tenant Middleware

Create a middleware that identifies tenants and injects context:

```python
# api/middleware/tenant.py
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logger = logging.getLogger(__name__)

class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware to identify tenant and inject tenant context.
    Supports identification via:
    - Subdomain (tenant.example.com)
    - Header (X-Tenant-ID)
    - JWT token claim
    - API key prefix
    """
    
    async def dispatch(self, request: Request, call_next):
        # Extract tenant identifier
        tenant_id = self._get_tenant_id(request)
        
        if not tenant_id:
            logger.warning("No tenant identifier found in request")
            raise HTTPException(status_code=400, detail="Tenant identifier required")
        
        # Validate tenant exists and is active
        tenant = await self._get_tenant(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        if not tenant.is_active:
            raise HTTPException(status_code=403, detail="Tenant deactivated")
        
        # Inject tenant context into request state
        request.state.tenant = tenant
        request.state.tenant_id = tenant_id
        
        # Log with tenant context
        logger.info(f"Request from tenant: {tenant_id}", extra={
            "tenant_id": tenant_id,
            "path": request.url.path,
            "method": request.method
        })
        
        # Process request
        response = await call_next(request)
        
        # Add tenant headers for debugging
        response.headers["X-Tenant-ID"] = tenant_id
        
        return response
    
    def _get_tenant_id(self, request: Request) -> Optional[str]:
        """Extract tenant ID from various sources."""
        # Priority 1: Header
        tenant_id = request.headers.get("X-Tenant-ID")
        if tenant_id:
            return tenant_id
        
        # Priority 2: Subdomain
        host = request.headers.get("host", "")
        if "." in host:
            subdomain = host.split(".")[0]
            if subdomain not in ["www", "api", "app"]:
                return subdomain
        
        # Priority 3: API key prefix (tenant_id:api_key)
        api_key = request.headers.get("X-API-Key", "")
        if ":" in api_key:
            return api_key.split(":")[0]
        
        return None
    
    async def _get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Fetch tenant from database/cache."""
        # TODO: Implement tenant lookup from database
        pass
```

### Step 2: Tenant-Aware Services

Modify services to use tenant context:

```python
# src/services/tenant_aware_chroma.py
from fastapi import Request
import chromadb
from chromadb.config import Settings

class TenantAwareChromaManager:
    """
    Manages ChromaDB collections per tenant with automatic isolation.
    """
    
    def __init__(self, base_path: str = "./data/tenants"):
        self.base_path = base_path
        self._clients = {}
    
    def get_client(self, tenant_id: str):
        """Get or create ChromaDB client for tenant."""
        if tenant_id not in self._clients:
            tenant_path = f"{self.base_path}/{tenant_id}/chroma"
            
            # Ensure directory exists
            os.makedirs(tenant_path, exist_ok=True)
            
            # Create isolated client
            self._clients[tenant_id] = chromadb.Client(
                Settings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=tenant_path,
                    anonymized_telemetry=False
                )
            )
        
        return self._clients[tenant_id]
    
    def get_collection(self, request: Request, collection_name: str = "default"):
        """Get tenant-specific collection."""
        tenant_id = request.state.tenant_id
        client = self.get_client(tenant_id)
        
        return client.get_or_create_collection(
            name=collection_name,
            metadata={"tenant_id": tenant_id}
        )
    
    def delete_tenant_data(self, tenant_id: str):
        """Delete all data for a tenant (GDPR compliance)."""
        import shutil
        tenant_path = f"{self.base_path}/{tenant_id}"
        if os.path.exists(tenant_path):
            shutil.rmtree(tenant_path)
        
        if tenant_id in self._clients:
            del self._clients[tenant_id]
```

### Step 3: Tenant Database Schema

```sql
-- migrations/001_tenant_schema.sql

-- Tenants table
CREATE TABLE tenants (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    plan VARCHAR(50) DEFAULT 'basic',  -- basic, pro, enterprise
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    settings JSONB DEFAULT '{}',
    quota_limits JSONB DEFAULT '{
        "max_documents": 1000,
        "max_storage_mb": 1024,
        "max_users": 10,
        "max_queries_per_day": 10000
    }'
);

-- Users table (per tenant)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(255) REFERENCES tenants(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'user',  -- admin, user, viewer
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    UNIQUE(tenant_id, email)
);

-- Audit logs (per tenant)
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(255) REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id VARCHAR(255),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- API keys (per tenant)
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(255) REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    permissions JSONB DEFAULT '["read", "write"]',
    is_active BOOLEAN DEFAULT TRUE,
    expires_at TIMESTAMP,
    last_used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document tracking (per tenant)
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(255) REFERENCES tenants(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    file_hash VARCHAR(64) NOT NULL,
    file_size_mb DECIMAL(10,2),
    page_count INTEGER,
    chunk_count INTEGER,
    status VARCHAR(50) DEFAULT 'pending',  -- pending, processing, completed, failed
    error_message TEXT,
    metadata JSONB,
    uploaded_by UUID REFERENCES users(id),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_users_tenant ON users(tenant_id);
CREATE INDEX idx_audit_logs_tenant ON audit_logs(tenant_id);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at);
CREATE INDEX idx_documents_tenant ON documents(tenant_id);
CREATE INDEX idx_documents_status ON documents(status);
```

### Step 4: Tenant Service Layer

```python
# src/services/tenant_service.py
from typing import Optional, List
from datetime import datetime
import asyncpg

class TenantService:
    """
    Core service for tenant management and operations.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db = db_pool
    
    async def create_tenant(
        self, 
        name: str, 
        slug: str, 
        plan: str = "basic"
    ) -> Tenant:
        """Create a new tenant with isolated resources."""
        
        # Create tenant record
        async with self.db.acquire() as conn:
            tenant = await conn.fetchrow(
                """
                INSERT INTO tenants (id, name, slug, plan)
                VALUES ($1, $2, $3, $4)
                RETURNING *
                """,
                slug, name, slug, plan
            )
        
        # Initialize tenant resources
        await self._initialize_tenant_resources(slug)
        
        return Tenant(**tenant)
    
    async def _initialize_tenant_resources(self, tenant_id: str):
        """Create isolated storage and database for tenant."""
        
        # Create directory structure
        import os
        paths = [
            f"./data/tenants/{tenant_id}/documents",
            f"./data/tenants/{tenant_id}/chroma",
            f"./data/tenants/{tenant_id}/backups",
            f"./data/tenants/{tenant_id}/temp"
        ]
        
        for path in paths:
            os.makedirs(path, exist_ok=True)
        
        # Initialize ChromaDB collection
        chroma_manager = TenantAwareChromaManager()
        client = chroma_manager.get_client(tenant_id)
        client.get_or_create_collection("default")
    
    async def get_tenant_usage(self, tenant_id: str) -> TenantUsage:
        """Get current resource usage for quota enforcement."""
        
        async with self.db.acquire() as conn:
            # Document count
            doc_count = await conn.fetchval(
                "SELECT COUNT(*) FROM documents WHERE tenant_id = $1",
                tenant_id
            )
            
            # Storage usage
            storage_mb = await conn.fetchval(
                """
                SELECT COALESCE(SUM(file_size_mb), 0) 
                FROM documents 
                WHERE tenant_id = $1
                """,
                tenant_id
            )
            
            # User count
            user_count = await conn.fetchval(
                "SELECT COUNT(*) FROM users WHERE tenant_id = $1 AND is_active = TRUE",
                tenant_id
            )
            
            # Daily queries (from Redis or audit logs)
            daily_queries = await self._get_daily_query_count(tenant_id)
        
        return TenantUsage(
            documents=doc_count,
            storage_mb=storage_mb,
            users=user_count,
            daily_queries=daily_queries
        )
    
    async def check_quota(self, tenant_id: str, operation: str) -> bool:
        """Check if tenant has quota available for operation."""
        
        usage = await self.get_tenant_usage(tenant_id)
        
        async with self.db.acquire() as conn:
            limits = await conn.fetchval(
                "SELECT quota_limits FROM tenants WHERE id = $1",
                tenant_id
            )
        
        # Check specific quota based on operation
        if operation == "upload" and usage.documents >= limits["max_documents"]:
            return False
        
        if operation == "query" and usage.daily_queries >= limits["max_queries_per_day"]:
            return False
        
        return True
```

### Step 5: Kubernetes Deployment

```yaml
# k8s/tenant-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alp-tenant-{{TENANT_ID}}
  namespace: alp-tenants
  labels:
    app: alp
    tenant: {{TENANT_ID}}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: alp
      tenant: {{TENANT_ID}}
  template:
    metadata:
      labels:
        app: alp
        tenant: {{TENANT_ID}}
    spec:
      containers:
      - name: alp-app
        image: alp:latest
        ports:
        - containerPort: 8000
        env:
        - name: TENANT_ID
          value: "{{TENANT_ID}}"
        - name: CHROMA_PERSIST_DIR
          value: "/data/chroma"
        - name: DOCUMENTS_DIR
          value: "/data/documents"
        volumeMounts:
        - name: tenant-data
          mountPath: /data
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "8Gi"
            cpu: "4000m"
      volumes:
      - name: tenant-data
        persistentVolumeClaim:
          claimName: alp-pvc-{{TENANT_ID}}
---
apiVersion: v1
kind: Service
metadata:
  name: alp-service-{{TENANT_ID}}
  namespace: alp-tenants
spec:
  selector:
    app: alp
    tenant: {{TENANT_ID}}
  ports:
  - port: 80
    targetPort: 8000
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: alp-ingress-{{TENANT_ID}}
  namespace: alp-tenants
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - {{TENANT_SLUG}}.alp.example.com
    secretName: alp-tls-{{TENANT_ID}}
  rules:
  - host: {{TENANT_SLUG}}.alp.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: alp-service-{{TENANT_ID}}
            port:
              number: 80
```

## Security Considerations

### Data Isolation
- Each tenant has separate ChromaDB instance
- Separate file storage directories
- Row-level security in shared database tables
- Tenant ID validation on every request

### Authentication & Authorization
```python
# api/dependencies/auth.py
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """Validate JWT and return user with tenant context."""
    
    token = credentials.credentials
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        
        # Verify tenant matches
        token_tenant = payload.get("tenant_id")
        request_tenant = request.state.tenant_id
        
        if token_tenant != request_tenant:
            raise HTTPException(status_code=403, detail="Tenant mismatch")
        
        # Get user
        user = await user_service.get_user(payload["user_id"])
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="Invalid user")
        
        # Add to request context
        request.state.user = user
        
        return user
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def require_admin(
    user: User = Depends(get_current_user)
) -> User:
    """Ensure user has admin role."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
```

### Audit Logging
```python
# src/services/audit_service.py
class AuditService:
    """
    Comprehensive audit logging for compliance and security.
    """
    
    async def log_event(
        self,
        tenant_id: str,
        user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        details: dict,
        request: Request
    ):
        """Log an audit event."""
        
        await self.db.execute(
            """
            INSERT INTO audit_logs 
            (tenant_id, user_id, action, resource_type, resource_id, 
             details, ip_address, user_agent)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """,
            tenant_id,
            user_id,
            action,
            resource_type,
            resource_id,
            json.dumps(details),
            request.client.host if request.client else None,
            request.headers.get("user-agent")
        )
        
        # Also send to external SIEM if configured
        await self._send_to_siem({
            "tenant_id": tenant_id,
            "action": action,
            "timestamp": datetime.utcnow().isoformat()
        })
```

## Quota & Rate Limiting

```python
# src/middleware/rate_limit.py
from fastapi import Request, HTTPException
from redis.asyncio import Redis

class RateLimitMiddleware:
    """
    Per-tenant rate limiting using Redis.
    """
    
    def __init__(self, redis: Redis):
        self.redis = redis
    
    async def check_rate_limit(
        self, 
        tenant_id: str, 
        endpoint: str,
        max_requests: int = 100,
        window: int = 3600  # 1 hour
    ):
        """Check if tenant has exceeded rate limit."""
        
        key = f"rate_limit:{tenant_id}:{endpoint}"
        
        # Increment counter
        current = await self.redis.incr(key)
        
        if current == 1:
            # Set expiry on first request
            await self.redis.expire(key, window)
        
        if current > max_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Max {max_requests} requests per {window}s"
            )
        
        return current
```

## Monitoring & Alerting

### Per-Tenant Metrics
```python
# src/monitoring/tenant_metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Define tenant-aware metrics
tenant_requests = Counter(
    'alp_tenant_requests_total',
    'Total requests per tenant',
    ['tenant_id', 'method', 'endpoint', 'status']
)

tenant_request_duration = Histogram(
    'alp_tenant_request_duration_seconds',
    'Request duration per tenant',
    ['tenant_id', 'endpoint']
)

tenant_storage_usage = Gauge(
    'alp_tenant_storage_usage_mb',
    'Storage usage per tenant',
    ['tenant_id']
)

tenant_active_users = Gauge(
    'alp_tenant_active_users',
    'Active users per tenant',
    ['tenant_id']
)
```

## Migration Strategy

### Single to Multi-Tenant

1. **Preparation Phase**
   ```bash
   # Backup existing data
   python scripts/backup_all_data.py
   
   # Create tenant for existing users
   python scripts/migrate_to_tenant.py --default-tenant "legacy"
   ```

2. **Database Migration**
   ```sql
   -- Create default tenant
   INSERT INTO tenants (id, name, slug, plan) 
   VALUES ('legacy', 'Legacy Users', 'legacy', 'enterprise');
   
   -- Migrate existing users
   INSERT INTO users (tenant_id, email, password_hash, role)
   SELECT 'legacy', email, password_hash, 'admin' FROM old_users;
   ```

3. **Data Migration**
   ```python
   # Move existing ChromaDB to tenant structure
   import shutil
   shutil.move("./data/chroma", "./data/tenants/legacy/chroma")
   shutil.move("./data/new_books", "./data/tenants/legacy/documents")
   ```

## Cost Analysis

### Pattern 1: Single Instance (per tenant/month)
- Compute: $20-50 (shared)
- Storage: $5-20 per GB
- Database: Included
- **Total: $50-100/tenant**

### Pattern 2: Kubernetes (per tenant/month)
- Pod (2 CPU, 4GB): $40-80
- Storage (100GB): $10-20
- Load balancer: $15-25
- **Total: $100-150/tenant**

### Pattern 3: Shared (per tenant/month)
- Compute: $5-10 (shared)
- Storage: $1-5 per GB
- Database: Included
- **Total: $10-20/tenant**

## Best Practices

1. **Always validate tenant context** - Never trust client-side tenant ID
2. **Use row-level security** - Even with separate databases
3. **Encrypt tenant data at rest** - Use per-tenant encryption keys
4. **Implement soft deletes** - Don't hard delete tenant data immediately
5. **Audit everything** - Log all tenant-scoped operations
6. **Test isolation** - Regular penetration testing per tenant boundary
7. **Monitor quotas** - Alert before limits are reached
8. **Backup per tenant** - Enable point-in-time recovery per tenant
9. **Document APIs** - Clear tenant-specific API documentation
10. **Train admins** - Tenant admins need security training

## Conclusion

Choose your pattern based on:
- **Number of tenants** (< 10: Pattern 1, 10-100: Pattern 1 or 2, > 100: Pattern 2)
- **Security requirements** (Highest: Pattern 2, Moderate: Pattern 1, Cost-focused: Pattern 3)
- **Resource budget** (Highest: Pattern 2, Moderate: Pattern 1, Lowest: Pattern 3)
- **Operational complexity** (Simplest: Pattern 1, Managed: Pattern 2 with K8s)

For most enterprises, **Pattern 1 (Single Instance, Database Per Tenant)** provides the best balance of isolation, cost, and operational simplicity.
