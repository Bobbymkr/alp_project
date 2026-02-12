/**
 * ALP Settings Validation Middleware
 * Backend middleware for validating settings updates
 * 
 * Features:
 * - Request body validation
 * - Security level enforcement
 * - Batch change validation
 * - Error aggregation
 * - Rate limiting for settings changes
 */

from fastapi import Request, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, validator, Field
from typing import List, Dict, Any, Optional, Union
from enum import Enum
import time
from datetime import datetime

# ============================================================================
# Security Levels
# ============================================================================

class SecurityLevel(str, Enum):
    USER = "user"
    POWER_USER = "power_user"
    ADMIN = "admin"

class SecurityRequirement(BaseModel):
    level: SecurityLevel
    requires_reauth: bool = False
    reason: Optional[str] = None

# Settings security mapping
SETTING_SECURITY_LEVELS: Dict[str, SecurityRequirement] = {
    # Level 1: User - Safe UI preferences
    "ui.theme": SecurityRequirement(level=SecurityLevel.USER),
    "ui.font_size": SecurityRequirement(level=SecurityLevel.USER),
    "ui.sidebar_collapsed": SecurityRequirement(level=SecurityLevel.USER),
    
    # Level 2: Power User - Model and behavior settings
    "model.temperature": SecurityRequirement(level=SecurityLevel.POWER_USER),
    "model.max_tokens": SecurityRequirement(level=SecurityLevel.POWER_USER),
    "model.embedding_device": SecurityRequirement(level=SecurityLevel.POWER_USER),
    "rag.top_k": SecurityRequirement(level=SecurityLevel.POWER_USER),
    "rag.similarity_threshold": SecurityRequirement(level=SecurityLevel.POWER_USER),
    
    # Level 3: Admin - Security and system settings
    "api.api_key": SecurityRequirement(
        level=SecurityLevel.ADMIN,
        requires_reauth=True,
        reason="Changing API key requires re-authentication"
    ),
    "security.max_login_attempts": SecurityRequirement(
        level=SecurityLevel.ADMIN,
        requires_reauth=True,
        reason="Security-critical setting"
    ),
    "security.backup_encryption_enabled": SecurityRequirement(level=SecurityLevel.ADMIN),
}

# ============================================================================
# Validation Schemas
# ============================================================================

class SettingChange(BaseModel):
    """Single setting change request"""
    key: str = Field(..., min_length=1, description="Setting key (e.g., 'temperature')")
    value: Any = Field(..., description="New value for the setting")
    category: str = Field(..., min_length=1, description="Setting category (e.g., 'model')")
    
    @validator('category')
    def validate_category(cls, v):
        allowed_categories = [
            'model', 'rag', 'text_processing', 
            'features', 'ui', 'security'
        ]
        if v not in allowed_categories:
            raise ValueError(f"Category must be one of: {allowed_categories}")
        return v

class SettingsUpdateRequest(BaseModel):
    """Batch settings update request"""
    changes: List[SettingChange] = Field(
        ..., 
        min_items=1, 
        max_items=50,
        description="List of setting changes to apply"
    )

class ValidationError(BaseModel):
    """Validation error details"""
    path: str
    message: str
    code: str
    value: Optional[Any] = None

class SecurityCheckResult(BaseModel):
    """Security validation result"""
    allowed: bool
    requires_reauth: bool = False
    reason: Optional[str] = None
    current_level: Optional[SecurityLevel] = None
    required_level: Optional[SecurityLevel] = None

# ============================================================================
# Validation Rules
# ============================================================================

VALIDATION_RULES: Dict[str, Dict[str, Any]] = {
    "model": {
        "model_name": {"type": "string", "min_length": 1, "max_length": 100},
        "temperature": {"type": "float", "min": 0.0, "max": 1.0},
        "max_tokens": {"type": "int", "min": 1, "max": 4096},
        "embedding_model": {"type": "string", "min_length": 1},
        "embedding_device": {"type": "enum", "values": ["cuda", "cpu", "auto"]},
    },
    "rag": {
        "top_k": {"type": "int", "min": 1, "max": 20},
        "similarity_threshold": {"type": "float", "min": 0.0, "max": 1.0},
        "citations_enabled": {"type": "bool"},
        "anti_hallucination": {"type": "bool"},
        "hierarchical_retrieval": {"type": "bool"},
    },
    "text_processing": {
        "chunk_size": {"type": "int", "min": 100, "max": 2000},
        "chunk_overlap": {"type": "int", "min": 0, "max": 500},
        "separators": {"type": "array", "min_items": 1, "item_type": "string"},
    },
    "features": {
        "vision_enabled": {"type": "bool"},
        "audio_enabled": {"type": "bool"},
        "auto_pilot": {"type": "bool"},
        "hierarchical_retrieval": {"type": "bool"},
        "real_time_sync": {"type": "bool"},
    },
    "ui": {
        "theme": {"type": "enum", "values": ["auto", "morning", "afternoon", "evening", "night"]},
        "font_size": {"type": "enum", "values": ["small", "medium", "large"]},
        "sidebar_collapsed": {"type": "bool"},
        "menu_animation_speed": {"type": "enum", "values": ["fast", "medium", "slow"]},
        "show_tutorial": {"type": "bool"},
    },
    "security": {
        "max_login_attempts": {"type": "int", "min": 1, "max": 10},
        "lockout_duration_seconds": {"type": "int", "min": 60, "max": 3600},
        "backup_encryption_enabled": {"type": "bool"},
        "require_password_on_resume": {"type": "bool"},
    },
}

# ============================================================================
# Validation Functions
# ============================================================================

def validate_type(value: Any, expected_type: str) -> tuple[bool, Optional[str]]:
    """Validate value type"""
    type_checks = {
        "string": lambda v: isinstance(v, str),
        "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "bool": lambda v: isinstance(v, bool),
        "array": lambda v: isinstance(v, list),
        "object": lambda v: isinstance(v, dict),
    }
    
    check = type_checks.get(expected_type)
    if not check:
        return False, f"Unknown type: {expected_type}"
    
    if not check(value):
        return False, f"Expected {expected_type}, got {type(value).__name__}"
    
    return True, None

def validate_range(value: Union[int, float], min_val: Optional[float], max_val: Optional[float]) -> tuple[bool, Optional[str]]:
    """Validate numeric range"""
    if min_val is not None and value < min_val:
        return False, f"Value {value} is below minimum {min_val}"
    
    if max_val is not None and value > max_val:
        return False, f"Value {value} is above maximum {max_val}"
    
    return True, None

def validate_string_length(value: str, min_len: Optional[int], max_len: Optional[int]) -> tuple[bool, Optional[str]]:
    """Validate string length"""
    if min_len is not None and len(value) < min_len:
        return False, f"String length {len(value)} is below minimum {min_len}"
    
    if max_len is not None and len(value) > max_len:
        return False, f"String length {len(value)} exceeds maximum {max_len}"
    
    return True, None

def validate_enum(value: Any, allowed_values: list) -> tuple[bool, Optional[str]]:
    """Validate enum value"""
    if value not in allowed_values:
        return False, f"Value must be one of: {allowed_values}"
    return True, None

def validate_array(value: list, min_items: Optional[int], max_items: Optional[int], item_type: Optional[str]) -> tuple[bool, Optional[str]]:
    """Validate array"""
    if min_items is not None and len(value) < min_items:
        return False, f"Array must have at least {min_items} items"
    
    if max_items is not None and len(value) > max_items:
        return False, f"Array cannot have more than {max_items} items"
    
    if item_type:
        for i, item in enumerate(value):
            valid, error = validate_type(item, item_type)
            if not valid:
                return False, f"Item {i}: {error}"
    
    return True, None

def validate_setting_value(key: str, value: Any, category: str) -> tuple[bool, Optional[str]]:
    """Validate a single setting value against schema"""
    # Get category rules
    category_rules = VALIDATION_RULES.get(category, {})
    if not category_rules:
        # Unknown category - allow with warning (extensibility)
        return True, None
    
    # Get key rules
    key_rules = category_rules.get(key)
    if not key_rules:
        # Unknown key - allow with warning (extensibility)
        return True, None
    
    # Validate type
    valid, error = validate_type(value, key_rules["type"])
    if not valid:
        return False, error
    
    # Type-specific validation
    if key_rules["type"] in ["int", "float"]:
        valid, error = validate_range(value, key_rules.get("min"), key_rules.get("max"))
        if not valid:
            return False, error
    
    elif key_rules["type"] == "string":
        valid, error = validate_string_length(value, key_rules.get("min_length"), key_rules.get("max_length"))
        if not valid:
            return False, error
    
    elif key_rules["type"] == "enum":
        valid, error = validate_enum(value, key_rules.get("values", []))
        if not valid:
            return False, error
    
    elif key_rules["type"] == "array":
        valid, error = validate_array(value, key_rules.get("min_items"), key_rules.get("max_items"), key_rules.get("item_type"))
        if not valid:
            return False, error
    
    return True, None

# ============================================================================
# Security Validation
# ============================================================================

def validate_security_level(
    setting_path: str,
    user_level: SecurityLevel,
    is_reauthenticated: bool = False
) -> SecurityCheckResult:
    """Check if user can modify a setting"""
    requirement = SETTING_SECURITY_LEVELS.get(setting_path)
    
    if not requirement:
        return SecurityCheckResult(
            allowed=True,
            reason="Unknown setting - no security restrictions",
            current_level=user_level,
            required_level=SecurityLevel.USER
        )
    
    level_order = [SecurityLevel.USER, SecurityLevel.POWER_USER, SecurityLevel.ADMIN]
    user_index = level_order.index(user_level)
    required_index = level_order.index(requirement.level)
    
    if user_index < required_index:
        return SecurityCheckResult(
            allowed=False,
            reason=f"Setting requires {requirement.level.value} privileges. Current level: {user_level.value}",
            current_level=user_level,
            required_level=requirement.level
        )
    
    if requirement.requires_reauth and not is_reauthenticated:
        return SecurityCheckResult(
            allowed=False,
            requires_reauth=True,
            reason=requirement.reason or "Re-authentication required",
            current_level=user_level,
            required_level=requirement.level
        )
    
    return SecurityCheckResult(
        allowed=True,
        current_level=user_level,
        required_level=requirement.level
    )

# ============================================================================
# Request Validation Middleware
# ============================================================================

class SettingsValidationMiddleware:
    """Middleware for validating settings update requests"""
    
    def __init__(self):
        # Rate limiting storage
        self.rate_limit_store: Dict[str, List[float]] = {}
        self.max_requests = 10  # Max 10 requests per minute
        self.window_seconds = 60
    
    def check_rate_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit"""
        now = time.time()
        
        # Get user's request history
        user_requests = self.rate_limit_store.get(user_id, [])
        
        # Remove old requests outside window
        user_requests = [t for t in user_requests if now - t < self.window_seconds]
        
        # Check limit
        if len(user_requests) >= self.max_requests:
            return False
        
        # Add current request
        user_requests.append(now)
        self.rate_limit_store[user_id] = user_requests
        
        return True
    
    async def validate_request(
        self,
        request: Request,
        user_level: SecurityLevel = SecurityLevel.USER,
        is_reauthenticated: bool = False
    ) -> tuple[bool, List[ValidationError], List[Dict[str, Any]]]:
        """Validate entire settings update request"""
        errors: List[ValidationError] = []
        allowed_changes: List[Dict[str, Any]] = []
        
        # Parse request body
        try:
            body = await request.json()
            update_request = SettingsUpdateRequest(**body)
        except Exception as e:
            errors.append(ValidationError(
                path="request",
                message=f"Invalid request body: {str(e)}",
                code="INVALID_REQUEST"
            ))
            return False, errors, []
        
        # Validate each change
        for i, change in enumerate(update_request.changes):
            path = f"changes[{i}]"
            setting_path = f"{change.category}.{change.key}"
            
            # Validate value
            valid, error = validate_setting_value(change.key, change.value, change.category)
            if not valid:
                errors.append(ValidationError(
                    path=f"{path}.{setting_path}",
                    message=error or "Validation failed",
                    code="VALIDATION_ERROR",
                    value=change.value
                ))
                continue
            
            # Validate security level
            security_result = validate_security_level(
                setting_path, user_level, is_reauthenticated
            )
            
            if not security_result.allowed:
                errors.append(ValidationError(
                    path=f"{path}.{setting_path}",
                    message=security_result.reason or "Permission denied",
                    code="SECURITY_ERROR",
                    value=change.value
                ))
                continue
            
            # Check if re-authentication is required
            if security_result.requires_reauth:
                errors.append(ValidationError(
                    path=f"{path}.{setting_path}",
                    message="Re-authentication required",
                    code="REAUTH_REQUIRED",
                    value=change.value
                ))
                continue
            
            # Change is valid and allowed
            allowed_changes.append({
                "key": change.key,
                "value": change.value,
                "category": change.category,
                "path": setting_path,
                "security_level": security_result.required_level.value if security_result.required_level else None
            })
        
        return len(errors) == 0, errors, allowed_changes

# ============================================================================
# Dependency for FastAPI
# ============================================================================

validation_middleware = SettingsValidationMiddleware()

async def validate_settings_update(
    request: Request,
    user_level: SecurityLevel = SecurityLevel.USER
) -> tuple[bool, List[ValidationError], List[Dict[str, Any]]]:
    """FastAPI dependency for validating settings updates"""
    return await validation_middleware.validate_request(request, user_level)

# ============================================================================
# Error Response Helpers
# ============================================================================

def create_validation_error_response(errors: List[ValidationError]) -> Dict[str, Any]:
    """Create standardized validation error response"""
    return {
        "status": "error",
        "code": "VALIDATION_ERROR",
        "message": f"Validation failed with {len(errors)} error(s)",
        "errors": [
            {
                "path": e.path,
                "message": e.message,
                "code": e.code,
                "value": e.value
            }
            for e in errors
        ],
        "timestamp": datetime.now().isoformat()
    }

def create_security_error_response(result: SecurityCheckResult) -> Dict[str, Any]:
    """Create security error response"""
    return {
        "status": "error",
        "code": "SECURITY_ERROR",
        "message": result.reason or "Permission denied",
        "requires_reauth": result.requires_reauth,
        "current_level": result.current_level.value if result.current_level else None,
        "required_level": result.required_level.value if result.required_level else None,
        "timestamp": datetime.now().isoformat()
    }

# ============================================================================
# Usage Example in FastAPI endpoint
# ============================================================================

"""
from fastapi import APIRouter, Depends, Request

router = APIRouter()

@router.patch("/settings")
async def update_settings(
    request: Request,
    user_level: SecurityLevel = SecurityLevel.USER,  # From auth
    is_reauthenticated: bool = False  # From auth
):
    # Validate request
    is_valid, errors, allowed_changes = await validation_middleware.validate_request(
        request, user_level, is_reauthenticated
    )
    
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=create_validation_error_response(errors)
        )
    
    if not allowed_changes:
        raise HTTPException(
            status_code=400,
            detail="No valid changes to apply"
        )
    
    # Apply changes
    for change in allowed_changes:
        # Update settings logic here
        pass
    
    return {
        "status": "success",
        "updated": [c["path"] for c in allowed_changes],
        "timestamp": datetime.now().isoformat()
    }
"""
