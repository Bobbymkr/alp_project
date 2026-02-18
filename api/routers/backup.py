"""
Backup API Router
System backup endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException

from api.models.common import APIKeyModel, BackupResponse
from api.core.dependencies import get_api_key, get_config, get_logger

router = APIRouter(tags=["System"])


@router.post(
    "/backup",
    response_model=BackupResponse,
    summary="Create Backup",
    description="Create an encrypted backup of the system data including vector database, configuration, and metadata.",
    responses={
        200: {
            "description": "Backup created successfully",
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Backup creation failed"},
    },
    dependencies=[Depends(get_api_key)],
)
async def create_backup_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Create encrypted system backup including:
    - Vector database with document embeddings
    - System configuration
    - Metadata and analytics data
    - Processing logs (optional)
    """
    config = get_config()
    logger = get_logger()

    try:
        from src.utils import create_system_backup

        backup_path = create_system_backup()

        if logger:
            logger.info(f"API backup created: {backup_path}")

        return BackupResponse(
            status="success",
            backup_path=backup_path,
            message=f"Backup created successfully at {backup_path}",
        )

    except Exception as e:
        if logger:
            logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}") from e
