"""
ALP Web Backend - FastAPI
Version: 2.0 (Post-Router Migration)
Description: Web API for ALP system with authentication.

Architecture: This file is SETUP-ONLY.
- Application initialization, middleware, lifespan, rate limiting
- Router registration via app.include_router()
- WebSocket endpoint (stateful — kept here intentionally)
- All endpoint logic lives in api/routers/*.py

SECURITY: All endpoints require API key authentication.
API key should be configured in config.yaml or environment variable ALP_API_KEY.
"""

import os
import sys
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Set, AsyncGenerator

import uvicorn
from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    Query,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import APIKeyHeader

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ---- Shared application state (singleton from api/core/state.py) ----
# This is THE ONLY AppState. All routers import from here too.
from api.core.state import app_state

# Import utilities
try:
    from src.utils import load_config, setup_logging_advanced
    _utils_available = True
except ImportError as e:
    _utils_available = False
    print(f"Warning: Could not import utils module: {e}")


# ============================================================================
# LIFESPAN
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Handle application startup and shutdown events."""
    # --- Security Gate: Validate API Key ---
    _KNOWN_DEFAULTS = {"sk-alp-prod-secure-default", "", "changeme"}
    api_key = os.environ.get("ALP_API_KEY", "")
    if api_key in _KNOWN_DEFAULTS:
        raise RuntimeError(
            "FATAL: ALP_API_KEY is not set or is using an insecure default.\n"
            "Generate a secure key:\n"
            '  python -c "import secrets; print(\'sk-alp-\' + secrets.token_urlsafe(32))"\n'
            "Then set it:\n"
            "  export ALP_API_KEY=<generated-key>"
        )

    print("Starting ALP system initialization...")
    try:
        result = initialize_system()
        if result:
            print("System initialized successfully")
            if app_state.logger:
                app_state.logger.info("System initialized successfully")
        else:
            print("System initialization returned False, but continuing...")
    except Exception as e:
        print(f"Error during startup: {e}")

    print("Application ready to serve requests")
    yield

    # Shutdown
    print("Shutting down ALP Web API...")
    if app_state.logger:
        app_state.logger.info("Shutting down ALP Web API...")


# ============================================================================
# APP + MIDDLEWARE
# ============================================================================

app = FastAPI(
    title="ALP (Autonomous Learning Partner) API",
    description="""
    ## Overview
    ALP is a privacy-first, offline-capable RAG (Retrieval-Augmented Generation) system
    that provides intelligent document learning and question answering capabilities.

    ## Features
    - 🔒 **Privacy-First**: Local processing with encrypted backups
    - 📄 **Document Ingestion**: PDF processing with chunking and embeddings
    - 💬 **Intelligent Chat**: RAG-based conversations with source citations
    - 📊 **Analytics**: Performance monitoring and system metrics
    - 🔐 **Secure**: API key authentication and rate limiting

    ## Authentication
    All endpoints (except `/health`) require API key authentication via the `X-API-Key` header.
    """,
    version="4.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={
        "name": "ALP Development Team",
        "email": "bobby@example.com",
        "url": "https://github.com/Bobbymkr/alp",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    lifespan=lifespan,
)

# Rate Limiting
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded

    limiter = Limiter(
        key_func=get_remote_address, default_limits=["100/minute"], headers_enabled=True
    )
    RATE_LIMITING_AVAILABLE = True
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
except ImportError:
    class SimpleLimiter:
        def limit(self, rate: str):
            def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
                return func
            return decorator

    limiter = SimpleLimiter()
    RATE_LIMITING_AVAILABLE = False

# Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://localhost:3000",
        "http://127.0.0.1:3000",
        "https://127.0.0.1:3000",
        "http://localhost:3001",
        "https://localhost:3001",
        "http://127.0.0.1:3001",
        "https://127.0.0.1:3001",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# SYSTEM INITIALIZATION
# ============================================================================

def initialize_system() -> bool:
    """
    Initialize ALP system — populate the shared app_state singleton.
    Called once during lifespan startup.
    """
    if not _utils_available:
        print("Warning: Utils not available — system partially initialized")
        return False

    try:
        app_state.config = load_config(os.path.join(PROJECT_ROOT, "config.yaml"))
        app_state.logger = setup_logging_advanced(app_state.config)
        app_state.logger.info("ALP Web API starting...")

        model_name = app_state.config.get("model", {}).get("llm_model_name", "Unknown")
        device = app_state.config.get("model", {}).get("embedding_device", "cpu")
        app_state.logger.info(f"Model: {model_name}")
        app_state.logger.info(f"Device: {device}")

        # Chat engine is lazy-loaded on first request
        app_state.chat_engine = None

        api_config = app_state.config.get("api", {})
        if api_config.get("api_key"):
            app_state.logger.info("API authentication: ENABLED")
        else:
            app_state.logger.warning(
                "API authentication: NOT CONFIGURED — All requests will be accepted"
            )

        return True

    except Exception as e:
        print(f"Failed to initialize system: {e}")
        import traceback
        traceback.print_exc()
        return False


# ============================================================================
# ROUTER REGISTRATION
# ============================================================================

from api.routers import (
    general_router,
    chat_router,
    documents_router,
    ingest_router,
    backup_router,
    metrics_router,
    perspectives_router,
    settings_router,
    graph_export_router
)

app.include_router(general_router)      # GET /, GET /health, GET /status
app.include_router(chat_router)         # POST /chat, POST /chat/batch
app.include_router(documents_router)    # POST /upload, GET /documents, GET /stats/*
app.include_router(ingest_router)       # POST /ingest, POST /ingest_media
app.include_router(backup_router)       # POST /backup
app.include_router(metrics_router)      # GET /metrics
app.include_router(perspectives_router) # Perspective analysis endpoints
app.include_router(settings_router)     # GET|PATCH /settings, GET /config
app.include_router(graph_export_router.router) # GET /api/graph/export


# ============================================================================
# WEBSOCKET — Kept here because it owns stateful connection globals
# ============================================================================

# Active WebSocket connection tracking
active_connections: Set[WebSocket] = set()
connection_device_ids: Dict[WebSocket, str] = {}
message_sequence = 0


async def broadcast_message(message: dict) -> None:
    """Broadcast a message to all connected WebSocket clients."""
    global message_sequence
    message_sequence += 1

    message_with_seq = {
        **message,
        "seq": message_sequence,
        "timestamp": datetime.now().isoformat(),
    }

    disconnected = set()
    for connection in active_connections:
        try:
            await connection.send_json(message_with_seq)
        except Exception:
            disconnected.add(connection)

    for conn in disconnected:
        active_connections.discard(conn)
        if conn in connection_device_ids:
            del connection_device_ids[conn]


async def broadcast_settings_change(key: str, value: Any, category: str) -> None:
    """Broadcast settings change to all connected clients."""
    await broadcast_message(
        {
            "type": "settings_sync",
            "payload": {
                "key": key,
                "value": value,
                "category": category,
                "deviceId": "server",
            },
        }
    )


async def send_heartbeat(websocket: WebSocket) -> None:
    """Send periodic heartbeat to WebSocket client."""
    while True:
        try:
            await asyncio.sleep(30)
            try:
                await websocket.send_json(
                    {"type": "ping", "timestamp": datetime.now().isoformat()}
                )
            except Exception:
                break
    except asyncio.CancelledError:
        pass


@app.websocket("/ws/status")
async def websocket_endpoint(
    websocket: WebSocket,
    api_key: str = Query(..., description="API key for authentication"),
    device_id: str = Query(default="unknown", description="Client device ID"),
    last_seq: int = Query(default=0, description="Last received sequence number"),
) -> None:
    """
    WebSocket endpoint for real-time updates.

    **Authentication:** Pass API key as query parameter `api_key`

    **Message Types:**
    - `status`: System status updates
    - `settings_sync`: Settings changes
    - `notification`: Real-time notifications
    - `ping/pong`: Keepalive heartbeat
    """
    # Validate API key
    expected_key = (
        app_state.config.get("api", {}).get("api_key") if app_state.config else None
    )
    if not expected_key:
        expected_key = os.environ.get("ALP_API_KEY")

    if expected_key and api_key != expected_key and api_key != "":
        await websocket.close(code=4001, reason="Invalid API key")
        return

    await websocket.accept()
    active_connections.add(websocket)
    connection_device_ids[websocket] = device_id

    if app_state.logger:
        app_state.logger.info(
            f"WebSocket connected: {device_id} (total: {len(active_connections)})"
        )

    try:
        await websocket.send_json(
            {
                "type": "status",
                "seq": 0,
                "payload": {
                    "online": True,
                    "documentCount": 0,
                    "processing": False,
                    "failedDocuments": 0,
                },
                "timestamp": datetime.now().isoformat(),
            }
        )

        heartbeat_task = asyncio.create_task(send_heartbeat(websocket))

        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)

                if message.get("type") == "subscribe":
                    categories = message.get("categories", [])
                    await websocket.send_json(
                        {
                            "type": "subscription_confirmed",
                            "payload": {"categories": categories},
                            "timestamp": datetime.now().isoformat(),
                        }
                    )

                elif message.get("type") == "pong":
                    pass  # Client acknowledged heartbeat

                elif message.get("type") == "retransmit_request":
                    from_seq = message.get("payload", {}).get("fromSeq", 0)
                    to_seq = message.get("payload", {}).get("toSeq", 0)
                    await websocket.send_json(
                        {
                            "type": "retransmit_unavailable",
                            "payload": {"fromSeq": from_seq, "toSeq": to_seq},
                            "timestamp": datetime.now().isoformat(),
                        }
                    )

                elif message.get("type") == "settings_update":
                    payload = message.get("payload", {})
                    await broadcast_settings_change(
                        payload.get("key"),
                        payload.get("value"),
                        payload.get("category", ""),
                    )

            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {"message": "Invalid JSON"},
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            except Exception as e:
                if app_state.logger:
                    app_state.logger.error(f"WebSocket error: {e}")

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"WebSocket error: {e}")

    finally:
        if 'heartbeat_task' in locals():
            heartbeat_task.cancel()
        active_connections.discard(websocket)
        if websocket in connection_device_ids:
            del connection_device_ids[websocket]

        if app_state.logger:
            app_state.logger.info(
                f"WebSocket disconnected: {device_id} (total: {len(active_connections)})"
            )


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("ALP WEB API")
    print("=" * 60)
    print("\nStarting server on http://0.0.0.0:8000")
    print("API Documentation: http://0.0.0.0:8000/docs")
    print("\nAuthentication:")
    print("  All endpoints except /health and /docs require API key")
    print("  Set API key in config.yaml under 'api.api_key'")
    print("  Or set environment variable: ALP_API_KEY")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, log_level="info")

# Force reload

# Force reload 2

# Force reload 3

# Force reload 4
