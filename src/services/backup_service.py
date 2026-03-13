import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional

from src.cli import ALPCLI
from src.security import SecurityManager

class BackupService:
    """
    Handles secure backup logic for ALP.
    Extracted from business_logic.py for better modularity.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger

    def create_backup(
        self, cli_interface: ALPCLI, security_manager: SecurityManager
    ) -> bool:
        """
        Create a backup of the database.

        Args:
            cli_interface: CLI interface for user interaction
            security_manager: Security manager for encryption

        Returns:
            True if backup was successful, False otherwise
        """
        cli_interface.show_header("💾 System Backup")

        try:
            chroma_db_dir = self.config.get("chromadb", {}).get(
                "persist_directory", "data/chroma_db"
            )

            if not os.path.exists(chroma_db_dir):
                cli_interface.show_error(
                    f"Database directory not found: {chroma_db_dir}"
                )
                self.logger.error(f"Backup failed: Directory {chroma_db_dir} not found")
                return False

            with cli_interface.console.status("[bold green]Creating secure backup..."):
                self.logger.info(f"Starting backup of {chroma_db_dir}")

                backup_name = "alp_db_backup"
                backup_path = security_manager.create_backup(chroma_db_dir, backup_name)

                if backup_path:
                    # Verify backup
                    if security_manager.verify_backup_exists(backup_path):
                        self.logger.info(f"Backup verified successfully: {backup_path}")
                        
                        # Clean up old backups
                        max_backups = self.config.get("backup", {}).get(
                            "max_backup_count", 5
                        )
                        security_manager.cleanup_old_backups(max_backups)

                        cli_interface.show_success(
                            f"Backup created and verified successfully:\n[cyan]{backup_path}[/cyan]"
                        )
                        
                        # Show backup strategy info
                        backup_freq = self.config.get("backup", {}).get(
                            "backup_frequency_days", 7
                        )
                        cli_interface.show_info(
                            f"System is configured to keep the last {max_backups} backups."
                        )
                        
                        return True
                    else:
                        cli_interface.show_error("Backup created but failed verification")
                        self.logger.error("Backup verification failed")
                        return False
                else:
                    cli_interface.show_error("Failed to create backup")
                    self.logger.error("Backup creation failed")
                    return False

        except Exception as e:
            self.logger.error(f"Backup process failed: {e}")
            cli_interface.show_error(f"Backup failed: {e}")
            return False
