"""
Settings API Router
Settings management endpoints.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from api.models.settings import (
    SettingsResponse,
    SettingsUpdateRequest,
    SettingsUpdateResponse,
    SettingValue,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_logger
from api.services.settings_service import (
    load_settings,
    save_settings,
    validate_setting_value,
    get_last_updated,
)

router = APIRouter(tags=["Settings"])


@router.get(
    "/settings",
    response_model=SettingsResponse,
    summary="Get All Settings",
    description="Retrieve all system settings organized by category.",
    responses={
        200: {"description": "Settings retrieved successfully"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_settings(
    category: Optional[str] = None, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get system settings.

    Parameters:
    - `category`: Optional category filter (model, rag, text_processing, features, ui, security)
    """
    settings = load_settings()

    if category:
        if category in settings:
            return SettingsResponse(
                settings={category: settings[category]},
                timestamp=get_last_updated() or datetime.now().isoformat(),
            )
        else:
            raise HTTPException(
                status_code=404, detail=f"Category '{category}' not found"
            )

    return SettingsResponse(
        settings=settings,
        timestamp=get_last_updated() or datetime.now().isoformat(),
    )


@router.get(
    "/settings/{category}/{key}",
    response_model=SettingValue,
    summary="Get Specific Setting",
    description="Retrieve a specific setting value by category and key.",
    responses={
        200: {"description": "Setting retrieved successfully"},
        401: {"description": "Invalid or missing API key"},
        404: {"description": "Setting not found"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_setting(
    category: str, key: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get a specific setting value.

    Parameters:
    - `category`: Setting category (e.g., model, rag, features)
    - `key`: Setting key (e.g., temperature, top_k)
    """
    settings = load_settings()

    if category not in settings:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")

    if key not in settings[category]:
        raise HTTPException(
            status_code=404,
            detail=f"Setting '{key}' not found in category '{category}'",
        )

    return SettingValue(
        key=key,
        value=settings[category][key],
        category=category,
        timestamp=get_last_updated() or datetime.now().isoformat(),
    )


@router.patch(
    "/settings",
    response_model=SettingsUpdateResponse,
    summary="Update Settings",
    description="Update one or more settings with validation.",
    responses={
        200: {"description": "Settings updated successfully"},
        400: {"description": "Validation error"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def update_settings(
    request: SettingsUpdateRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Update multiple settings atomically.

    Request Body:
    {
        "changes": [
            {"key": "temperature", "value": 0.2, "category": "model"},
            {"key": "top_k", "value": 10, "category": "rag"}
        ]
    }
    """
    logger = get_logger()
    settings = load_settings()
    updated = []
    errors = []

    for change in request.changes:
        key = change.get("key")
        value = change.get("value")
        category = change.get("category", "")

        if not key or value is None:
            errors.append(f"Missing key or value in change: {change}")
            continue

        is_valid, error_msg = validate_setting_value(key, value, category)
        if not is_valid:
            errors.append(f"{category}.{key}: {error_msg}")
            continue

        if category not in settings:
            settings[category] = {}

        settings[category][key] = value
        updated.append(f"{category}.{key}")

    if updated:
        if save_settings(settings):
            if logger:
                logger.info(f"Settings updated: {updated}")
        else:
            errors.append("Failed to persist settings to storage")

    return SettingsUpdateResponse(
        status="success" if not errors else "partial_success",
        updated=updated,
        errors=errors,
        timestamp=datetime.now().isoformat(),
    )
