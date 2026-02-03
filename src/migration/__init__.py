"""
Phoenix Migration System for ALP
Version: 1.0
Description: Automatic database migration when embedding models change
Ensures zero data loss and transparent user experience during model upgrades

This module provides enterprise-grade migration capabilities:
- Automatic migration detection
- Atomic collection swaps
- Rollback capabilities
- Progress tracking
- Safety validations
"""

__version__ = "1.0.0"

from src.migration.migration_manager import MigrationManager
from src.migration.migration_state import MigrationState, MigrationStatus

__all__ = [
    "MigrationManager",
    "MigrationState",
    "MigrationStatus",
]
