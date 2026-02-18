"""
ALP API Routers Package
FastAPI routers for different endpoint groups.

Usage:
    from api.routers import general, chat, documents, ingest, backup, metrics
"""

from api.routers.general import router as general_router
from api.routers.chat import router as chat_router
from api.routers.documents import router as documents_router
from api.routers.ingest import router as ingest_router
from api.routers.backup import router as backup_router
from api.routers.metrics import router as metrics_router
from api.routers.perspectives import router as perspectives_router
from api.routers.settings import router as settings_router

__all__ = [
    "general_router",
    "chat_router",
    "documents_router",
    "ingest_router",
    "backup_router",
    "metrics_router",
    "perspectives_router",
    "settings_router",
]
