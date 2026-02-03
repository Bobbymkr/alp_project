"""
Migration API Routes for Phoenix Migration System
Version: 1.0
Description: FastAPI endpoints for controlling database migrations
"""

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Import migration system
try:
    from src.migration import MigrationManager
    from src.migration.migration_state import MigrationStateManager, MigrationStatus

    MIGRATION_AVAILABLE = True
except ImportError as e:
    logger.error(f"Migration system not available: {e}")
    MIGRATION_AVAILABLE = False
    MigrationManager = None

try:
    from src.utils import load_config

    UTILS_AVAILABLE = True
except ImportError:
    UTILS_AVAILABLE = False
    load_config = None


# Pydantic models for request/response
class MigrationStatusResponse(BaseModel):
    """Response model for migration status endpoint."""

    migration_needed: bool = Field(..., description="Whether migration is required")
    read_only_mode: bool = Field(..., description="System is in read-only mode")
    current_model: str = Field(..., description="Currently configured embedding model")
    stored_model: str = Field(..., description="Model used to build existing database")
    last_migration: Optional[str] = Field(
        None, description="Timestamp of last migration"
    )
    last_status: str = Field(..., description="Status of last migration attempt")
    is_migrating: bool = Field(
        ..., description="Whether migration is currently running"
    )
    message: str = Field(..., description="Human-readable status message")


class MigrationProgressDetail(BaseModel):
    """Detailed progress information during migration."""

    status: str = Field(..., description="Current migration phase")
    current_file: str = Field(..., description="File currently being processed")
    files_processed: int = Field(..., description="Number of files completed")
    total_files: int = Field(..., description="Total files to process")
    progress_percent: float = Field(..., description="Progress percentage (0-100)")
    eta_seconds: Optional[int] = Field(None, description="Estimated time remaining")
    start_time: Optional[str] = Field(None, description="Migration start timestamp")
    failed_files_count: int = Field(0, description="Number of files that failed")


class MigrationCheckResponse(BaseModel):
    """Response for migration check endpoint."""

    migration_needed: bool = Field(..., description="Whether migration is required")
    current_model: str = Field(..., description="Target model from config")
    stored_model: str = Field(..., description="Model of existing database")
    document_count: int = Field(0, description="Number of documents in current DB")
    message: str = Field(..., description="Status message")


class MigrationStartRequest(BaseModel):
    """Request model for starting migration."""

    background: bool = Field(default=True, description="Run in background thread")
    skip_backup: bool = Field(
        default=False, description="Skip backup creation (dangerous)"
    )


class MigrationResultResponse(BaseModel):
    """Response model for migration result."""

    success: bool = Field(..., description="Whether operation succeeded")
    message: str = Field(..., description="Status message")
    documents_processed: int = Field(0, description="Number of documents processed")
    time_elapsed_seconds: float = Field(0.0, description="Time taken in seconds")
    old_model: str = Field("", description="Previous embedding model")
    new_model: str = Field("", description="New embedding model")
    backup_location: str = Field("", description="Path to backup")
    failed_files: list = Field(
        default_factory=list, description="Files that failed processing"
    )
    validation_passed: bool = Field(False, description="Whether validation passed")
    progress: Optional[MigrationProgressDetail] = Field(
        None, description="Current progress if background"
    )


class RollbackResponse(BaseModel):
    """Response model for rollback operation."""

    success: bool = Field(..., description="Whether rollback succeeded")
    message: str = Field(..., description="Status message")
    backup_used: Optional[str] = Field(None, description="Backup that was restored")


# Create router
router = APIRouter(
    prefix="/migration",
    tags=["migration"],
    responses={
        503: {"description": "Migration system unavailable"},
        423: {"description": "System in read-only mode"},
        409: {"description": "Migration already in progress"},
    },
)


def get_config() -> Dict[str, Any]:
    """Load configuration for dependency injection."""
    if UTILS_AVAILABLE and load_config:
        return load_config()
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Configuration system unavailable",
    )


def get_migration_manager(
    config: Dict[str, Any] = Depends(get_config),
) -> MigrationManager:
    """Get migration manager instance."""
    if not MIGRATION_AVAILABLE or MigrationManager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Migration system not available",
        )
    return MigrationManager(config)


@router.get(
    "/status",
    response_model=MigrationStatusResponse,
    summary="Get migration status",
    description="Returns current migration status including whether migration is needed and system read-only state.",
)
async def get_migration_status(
    manager: MigrationManager = Depends(get_migration_manager),
) -> MigrationStatusResponse:
    """Get current migration status and progress."""
    try:
        status_dict = manager.get_status()
        needed, current, stored = manager.check_migration_needed()

        # Build message
        if status_dict.get("is_migrating"):
            message = "Migration is currently in progress"
        elif status_dict.get("read_only_mode"):
            message = f"Migration required: '{stored}' -> '{current}'. Call POST /migration/start to begin."
        elif status_dict.get("migration_needed"):
            message = f"Migration recommended: '{stored}' -> '{current}'"
        else:
            message = "System is up to date"

        return MigrationStatusResponse(
            migration_needed=status_dict.get("migration_needed", False),
            read_only_mode=status_dict.get("read_only_mode", False),
            current_model=current,
            stored_model=stored,
            last_migration=status_dict.get("last_migration"),
            last_status=status_dict.get("last_status", "unknown"),
            is_migrating=status_dict.get("is_migrating", False),
            message=message,
        )

    except Exception as e:
        logger.exception("Error getting migration status")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get migration status: {str(e)}",
        )


@router.get(
    "/progress",
    response_model=Optional[MigrationProgressDetail],
    summary="Get migration progress",
    description="Returns detailed progress information for ongoing migration.",
)
async def get_migration_progress(
    manager: MigrationManager = Depends(get_migration_manager),
) -> Optional[MigrationProgressDetail]:
    """Get detailed progress of ongoing migration."""
    try:
        status_dict = manager.get_status()
        progress = status_dict.get("progress")

        if not progress:
            return None

        return MigrationProgressDetail(
            status=progress.get("status", "unknown"),
            current_file=progress.get("current_file", ""),
            files_processed=progress.get("files_processed", 0),
            total_files=progress.get("total_files", 0),
            progress_percent=progress.get("progress_percent", 0.0),
            eta_seconds=progress.get("eta_seconds"),
            start_time=progress.get("start_time"),
            failed_files_count=len(progress.get("failed_files", [])),
        )

    except Exception as e:
        logger.exception("Error getting migration progress")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get progress: {str(e)}",
        )


@router.post(
    "/check",
    response_model=MigrationCheckResponse,
    summary="Check if migration is needed",
    description="Performs a check to determine if database migration is required.",
)
async def check_migration(
    manager: MigrationManager = Depends(get_migration_manager),
) -> MigrationCheckResponse:
    """Check if migration is needed and return details."""
    try:
        needed, current, stored = manager.check_migration_needed()

        # Get document count
        doc_count = 0
        try:
            from src.ingest import ChromaDBManager

            db_manager = ChromaDBManager(manager.config, logger)
            db_manager.initialize_collection()
            stats = db_manager.get_collection_stats()
            doc_count = stats.get("document_count", 0)
        except Exception as e:
            logger.warning(f"Could not get document count: {e}")

        if needed:
            message = (
                f"Migration required: Model changed from '{stored}' to '{current}'"
            )
        else:
            message = (
                f"No migration needed. Current model '{current}' matches stored state."
            )

        return MigrationCheckResponse(
            migration_needed=needed,
            current_model=current,
            stored_model=stored,
            document_count=doc_count,
            message=message,
        )

    except Exception as e:
        logger.exception("Error checking migration status")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check migration: {str(e)}",
        )


@router.post(
    "/start",
    response_model=MigrationResultResponse,
    summary="Start migration",
    description="Triggers the automatic migration process. Can run in background or block until complete.",
    responses={
        409: {"description": "Migration already in progress"},
        400: {"description": "Migration not needed or invalid request"},
    },
)
async def start_migration(
    request: MigrationStartRequest,
    manager: MigrationManager = Depends(get_migration_manager),
) -> MigrationResultResponse:
    """Start the migration process."""
    try:
        # Check if migration is needed
        needed, current, stored = manager.check_migration_needed()

        if not needed:
            return MigrationResultResponse(
                success=True,
                message="No migration needed. Current model matches stored state.",
                old_model=stored,
                new_model=current,
            )

        # Start migration
        result = manager.start_migration(background=request.background)

        response = MigrationResultResponse(
            success=result.success,
            message=result.message,
            documents_processed=result.documents_processed,
            time_elapsed_seconds=result.time_elapsed_seconds,
            old_model=result.old_model,
            new_model=result.new_model,
            backup_location=result.backup_location,
            failed_files=result.failed_files,
            validation_passed=result.validation_passed,
        )

        # If background mode, include current progress
        if request.background and result.success:
            progress = manager.get_status().get("progress")
            if progress:
                response.progress = MigrationProgressDetail(
                    status=progress.get("status", "starting"),
                    current_file=progress.get("current_file", ""),
                    files_processed=progress.get("files_processed", 0),
                    total_files=progress.get("total_files", 0),
                    progress_percent=progress.get("progress_percent", 0.0),
                    eta_seconds=progress.get("eta_seconds"),
                    start_time=progress.get("start_time"),
                )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error starting migration")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start migration: {str(e)}",
        )


@router.post(
    "/stop",
    response_model=MigrationResultResponse,
    summary="Stop migration",
    description="Request to stop an ongoing migration process.",
)
async def stop_migration(
    manager: MigrationManager = Depends(get_migration_manager),
) -> MigrationResultResponse:
    """Stop an ongoing migration."""
    try:
        success = manager.stop_migration()

        if success:
            return MigrationResultResponse(
                success=True,
                message="Migration stop requested. The process will halt at the next checkpoint.",
            )
        else:
            return MigrationResultResponse(
                success=False,
                message="No migration is currently running.",
            )

    except Exception as e:
        logger.exception("Error stopping migration")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop migration: {str(e)}",
        )


@router.post(
    "/rollback",
    response_model=RollbackResponse,
    summary="Rollback migration",
    description="Rollback to pre-migration state using the most recent backup.",
    responses={
        404: {"description": "No backup available for rollback"},
    },
)
async def rollback_migration(
    manager: MigrationManager = Depends(get_migration_manager),
) -> RollbackResponse:
    """Rollback to pre-migration backup."""
    try:
        result = manager.rollback_migration()

        if result.success:
            return RollbackResponse(
                success=True,
                message=result.message,
                backup_used=result.backup_location,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=result.message
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error during rollback")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rollback failed: {str(e)}",
        )


@router.delete(
    "/cleanup",
    response_model=Dict[str, Any],
    summary="Cleanup old backups",
    description="Remove migration backups older than the retention period (7 days by default).",
)
async def cleanup_backups(
    manager: MigrationManager = Depends(get_migration_manager),
) -> Dict[str, Any]:
    """Cleanup old migration backups."""
    try:
        removed_count = manager.cleanup_old_backups()

        return {
            "success": True,
            "backups_removed": removed_count,
            "message": f"Removed {removed_count} old migration backups",
        }

    except Exception as e:
        logger.exception("Error cleaning up backups")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cleanup failed: {str(e)}",
        )


@router.get(
    "/health",
    summary="Migration system health",
    description="Quick health check for migration system availability.",
)
async def migration_health() -> Dict[str, Any]:
    """Health check for migration system."""
    return {
        "status": "healthy" if MIGRATION_AVAILABLE else "unavailable",
        "migration_system_available": MIGRATION_AVAILABLE,
        "config_available": UTILS_AVAILABLE,
    }
