"""
ALP Web Backend - FastAPI
Version: 4.0 (Post-Refactoring)
Description: Web API for ALP system with authentication
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

This module provides a REST API interface for the ALP system,
connecting the frontend to the core backend logic.

SECURITY: All endpoints require API key authentication.
API key should be configured in environment variable ALP_API_KEY.
"""

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Set, AsyncGenerator

import uvicorn
from fastapi import (
    FastAPI,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from api.core.state import app_state
from api.core.config import initialize_system
from api.middleware import RateLimitHeadersMiddleware
from api.routers import (
    general_router,
    chat_router,
    documents_router,
    ingest_router,
    backup_router,
    metrics_router,
    perspectives_router,
    settings_router,
)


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

    print("Shutting down ALP Web API...")
    if app_state.logger:
        app_state.logger.info("Shutting down ALP Web API...")


app = FastAPI(
    title="ALP (Autonomous Learning Partner) API",
    description="""
    ## Overview
    ALP is a privacy-first, offline-capable RAG (Retrieval-Augmented Generation) system
    that provides intelligent document learning and question answering capabilities.

    ## Features
    - **Privacy-First**: Local processing with encrypted backups
    - **Document Ingestion**: PDF processing with chunking and embeddings
    - **Intelligent Chat**: RAG-based conversations with source citations
    - **Analytics**: Performance monitoring and system metrics
    - **Secure**: API key authentication and rate limiting

    ## Authentication
    All endpoints (except `/health`) require API key authentication via the `X-API-Key` header.

    ## Usage
    1. Obtain API key from system administrator or environment variable `ALP_API_KEY`
    """,
    version="4.0.0",
    lifespan=lifespan,
)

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
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitHeadersMiddleware)

app.include_router(general_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(ingest_router)
app.include_router(backup_router)
app.include_router(metrics_router)
app.include_router(perspectives_router)
app.include_router(settings_router)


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
            await websocket.send_json(
                {"type": "ping", "timestamp": datetime.now().isoformat()}
            )
        except Exception:
            break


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

    **Protocol:**
    - Client sends: `{ "type": "subscribe", "categories": ["status", "settings"] }`
    - Server sends: `{ "type": "status", "seq": 1, "payload": {...}, "timestamp": "..." }`
    - Heartbeat: Server sends ping every 30s, client should respond with pong
    """
    from src.secure_keys import SecureKeyManager

    if not SecureKeyManager.is_configured():
        await websocket.close(code=4001, reason="API key not configured")
        return

    if not SecureKeyManager.validate_key(api_key):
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
                    pass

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
                    key = payload.get("key")
                    value = payload.get("value")
                    category = payload.get("category", "")

                    if key and value is not None:
                        await broadcast_settings_change(key, value, category)
                        await websocket.send_json(
                            {
                                "type": "settings_ack",
                                "payload": {"key": key, "saved": True},
                                "timestamp": datetime.now().isoformat(),
                            }
                        )

            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {"message": "Invalid JSON"},
                        "timestamp": datetime.now().isoformat(),
                    }
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"WebSocket error: {e}")
    finally:
        heartbeat_task.cancel()
        active_connections.discard(websocket)
        if websocket in connection_device_ids:
            del connection_device_ids[websocket]

        if app_state.logger:
            app_state.logger.info(
                f"WebSocket disconnected: {device_id} (total: {len(active_connections)})"
            )


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("ALP WEB API")
    print("=" * 60)
    print("\nStarting server on http://0.0.0.0:8000")
    print("API Documentation: http://0.0.0.0:8000/docs")
    print("\nAuthentication:")
    print("  All endpoints except /health and /docs require API key")
    print("  Set environment variable: ALP_API_KEY")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, log_level="info")
