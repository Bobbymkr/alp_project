"""
ALP Main Entry Point - Refactored
Version: 1.1.0 - Modular Architecture
Description: Clean, maintainable main entry point with separated concerns
Follows PROJECT RULES: Security First, User Authentication, Clean Code
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from typing import Any

# Import separated modules
from src.business_logic import ALPBusinessLogic
from src.cli import ALPCLI
from src.performance_tuner import ALPPerformanceTuner
from src.security import SecurityManager
from src.utils import (
    display_banner,
    ensure_directories_exist,
    load_config,
    setup_logging_advanced,
)

# Add src directory to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


class ALPApplication:
    """
    Main application class for the Autonomous Learning Partner.

    This is now a lightweight orchestrator that delegates to specialized modules.
    """

    def __init__(self) -> None:
        """Initialize the ALP application."""
        self.config: dict[str, Any] = None  # type: ignore[assignment]
        self.logger: logging.Logger = None  # type: ignore[assignment]
        self.security_manager: SecurityManager = None  # type: ignore[assignment]
        self.authenticated: bool = False

        # Module instances
        self.cli: ALPCLI = None  # type: ignore[assignment]
        self.business_logic: ALPBusinessLogic = None  # type: ignore[assignment]
        self.performance_tuner: ALPPerformanceTuner = None  # type: ignore[assignment]

    def initialize(self) -> bool:
        """
        Initialize the application and all modules.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Load configuration
            self.config = load_config()

            # Setup logging
            self.logger = setup_logging_advanced(self.config)
            self.logger.info("=" * 60)
            self.logger.info("ALP Application Starting...")
            self.logger.info("Version: 1.1.0 - Modular Architecture")
            self.logger.info("=" * 60)

            # Ensure all directories exist
            ensure_directories_exist(self.config)
            self.logger.info("Directory structure verified")

            # Create archive directories for file processing
            from src.utils.main import create_archive_directories

            if create_archive_directories(self.config):
                self.logger.info("Archive directories created")
            else:
                self.logger.warning("Failed to create some archive directories")

            # Initialize security manager
            self.security_manager = SecurityManager(self.config)
            self.logger.info("Security manager initialized")

            # Initialize CLI interface
            self.cli = ALPCLI(self.config, self.logger, self.security_manager)
            self.logger.info("CLI interface initialized")

            # Initialize business logic
            self.business_logic = ALPBusinessLogic(self.config, self.logger)
            self.logger.info("Business logic initialized")

            # Initialize performance tuner
            self.performance_tuner = ALPPerformanceTuner(self.config, self.logger)
            self.logger.info("Performance tuner initialized")

            return True

        except Exception as e:
            print(f"Error during initialization: {e}")
            if self.logger:
                self.logger.error(f"Initialization failed: {e}")
            return False

    def handle_first_run(self) -> bool:
        """
        Handle first-time setup using CLI module.

        Returns:
            True if setup successful, False otherwise
        """
        return self.cli.handle_first_run_setup()

    def authenticate_user(self) -> bool:
        """
        Authenticate the user using CLI module.

        Returns:
            True if authentication successful, False otherwise
        """
        return self.cli.handle_authentication()

    def run_main_loop(self) -> int:
        """
        Run the main application loop.

        Returns:
            Exit code (0 for success, 1 for error)
        """
        while True:
            try:
                # Display menu and get choice
                self.cli.display_main_menu()
                choice = self.cli.get_menu_choice()

                # Handle menu choice (Reduced menu - 6 options)
                if choice == "0":
                    # Exit
                    self.cli.display_success("Thank you for using ALP!")
                    return 0
                elif choice == "1":
                    # Ingest & Process Documents (with automatic archiving)
                    self.business_logic.ingest_documents(self.cli)
                    # Auto-display summary after ingestion
                    quality = self.business_logic.get_last_extraction_quality()
                    if quality:
                        self.cli.display_extraction_quality(quality)
                        self.cli.prompt_continue()
                elif choice == "2":
                    # Chat with knowledge base
                    self.business_logic.chat_with_knowledge_base(self.cli)
                elif choice == "3":
                    # Show dashboard
                    self.business_logic.show_dashboard(self.cli)
                elif choice == "4":
                    # Display settings
                    self.cli.display_settings()
                    self.cli.prompt_continue()
                elif choice == "5":
                    # Maintenance submenu
                    self._handle_maintenance_menu()
                elif choice == "6":
                    # Run Vision Features Demo
                    self.cli.display_info("Running Enhanced Vision Features Demo...")
                    import subprocess

                    try:
                        result = subprocess.run(
                            ["python", "demo_enhanced_vision.py"],
                            capture_output=True,
                            text=True,
                            timeout=60,
                        )
                        print(result.stdout)
                        if result.stderr:
                            print("[WARN] Demo warnings:", result.stderr)
                    except Exception as e:
                        self.cli.display_error(f"Demo failed: {e}")
                    self.cli.prompt_continue()

            except KeyboardInterrupt:
                self.cli.display_success("\nExiting ALP...")
                return 0
            except Exception as e:
                self.cli.display_error(f"An error occurred: {e}")
                self.logger.error(f"Error in main loop: {e}")
                self.cli.prompt_continue()

    def _handle_maintenance_menu(self) -> None:
        """
        Handle the maintenance submenu.

        Provides access to audit, backup, tuning, and file management.
        """
        while True:
            try:
                # Display maintenance menu
                self.cli.display_maintenance_menu()
                choice = self.cli.get_maintenance_choice()

                if choice == "0":
                    # Back to main menu
                    break
                elif choice == "1":
                    # Run Consistency Check (Audit)
                    self.business_logic.run_audit(self.cli)
                elif choice == "2":
                    # Create Backup
                    self.business_logic.create_backup(self.cli, self.security_manager)
                elif choice == "3":
                    # Performance Tuning
                    self.performance_tuner.handle_performance_tuning_menu(self.cli)
                elif choice == "4":
                    # System Health Check
                    self.business_logic.show_system_health(self.cli)
                elif choice == "5":
                    # View Failed Documents
                    self._view_failed_documents()
                elif choice == "6":
                    # Restore Files from Archive
                    self._restore_from_archive()

            except KeyboardInterrupt:
                break
            except Exception as e:
                self.cli.display_error(f"Maintenance menu error: {e}")
                self.logger.error(f"Error in maintenance menu: {e}")

    def _view_failed_documents(self) -> None:
        """Display list of failed documents for review."""
        failed_dir = self.config.get("paths", {}).get("failed_dir", "data/failed")

        if not os.path.exists(failed_dir):
            self.cli.display_info(
                f"No failed documents directory found at {failed_dir}"
            )
            return

        import glob

        failed_files = glob.glob(os.path.join(failed_dir, "*.pdf"))

        if not failed_files:
            self.cli.display_info("No failed documents found. Great job!")
            return

        print(f"\n📁 Failed Documents in {failed_dir}:")
        print("-" * 60)
        for i, file_path in enumerate(failed_files, 1):
            filename = os.path.basename(file_path)
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            print(f"{i}. {filename} ({size_mb:.2f} MB)")

        print(f"\nTotal: {len(failed_files)} failed document(s)")
        print("\nThese files can be:")
        print("  - Fixed and re-processed (move back to data/new_books/)")
        print("  - Deleted if no longer needed")
        print("  - Reviewed for errors")

        self.cli.prompt_continue()

    def _restore_from_archive(self) -> None:
        """Restore files from processed archive back to new_books."""
        import shutil

        processed_dir = self.config.get("paths", {}).get(
            "processed_dir", "data/processed"
        )
        new_books_dir = self.config.get("paths", {}).get(
            "new_books_dir", "data/new_books"
        )

        if not os.path.exists(processed_dir):
            self.cli.display_info(f"No processed directory found at {processed_dir}")
            return

        import glob

        archived_files = glob.glob(os.path.join(processed_dir, "*.pdf"))

        if not archived_files:
            self.cli.display_info("No archived files found to restore")
            return

        print(f"\n📁 Available files in {processed_dir}:")
        print("-" * 60)
        for i, file_path in enumerate(archived_files[:10], 1):  # Show first 10
            filename = os.path.basename(file_path)
            print(f"{i}. {filename}")

        if len(archived_files) > 10:
            print(f"... and {len(archived_files) - 10} more")

        print(f"\n⚠️  Warning: Restoring will re-process these files.")
        confirm = input("\nRestore all files to new_books/? (yes/no): ").strip().lower()

        if confirm == "yes":
            restored_count = 0
            for file_path in archived_files:
                try:
                    filename = os.path.basename(file_path)
                    target = os.path.join(new_books_dir, filename)

                    # Handle conflicts
                    if os.path.exists(target):
                        from datetime import datetime

                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        name, ext = os.path.splitext(filename)
                        target = os.path.join(new_books_dir, f"{name}_{timestamp}{ext}")

                    shutil.move(file_path, target)
                    restored_count += 1
                except Exception as e:
                    self.logger.error(f"Failed to restore {file_path}: {e}")

            print(f"✅ Restored {restored_count} file(s) to new_books/")
            print("Select 'Ingest & Process Documents' to re-process them")
        else:
            print("Restore cancelled")

        self.cli.prompt_continue()

    def run(self) -> int:
        """
        Run the complete application.

        Returns:
            Exit code (0 for success, 1 for error)
        """
        # Display banner
        display_banner()

        # Initialize application
        if not self.initialize():
            print("Application initialization failed")
            return 1

        # Validate that all modules are properly initialized
        assert self.config is not None
        assert self.logger is not None
        assert self.security_manager is not None
        assert self.cli is not None
        assert self.business_logic is not None
        assert self.performance_tuner is not None

        # Check if authentication is required
        if not self.config.get("security", {}).get("require_authentication", True):
            self.authenticated = True
        else:
            # Check if first-time setup is needed
            if not self.security_manager.get_security_status()["password_file_exists"]:
                # First time setup
                if not self.handle_first_run():
                    self.cli.display_error("First-time setup failed")
                    return 1
                self.authenticated = True
            else:
                # Authenticate existing user
                if not self.authenticate_user():
                    self.cli.display_error("Authentication failed")
                    return 1
                self.authenticated = True

        # Start main application loop
        if self.authenticated:
            try:
                return self.run_main_loop()
            except Exception as e:
                self.logger.error(f"Fatal error in main loop: {e}")
                self.cli.display_error(f"Fatal error: {e}")
                return 1
        else:
            self.cli.display_error("Not authenticated")
            return 1


def handle_command_line_args() -> int:
    """Handle command-line arguments for utility functions."""
    parser = argparse.ArgumentParser(description="ALP - Autonomous Learning Partner")
    parser.add_argument(
        "--rotate-logs",
        action="store_true",
        help="Manually trigger auto-pilot log rotation for testing",
    )

    args = parser.parse_args()

    if args.rotate_logs:
        print("Manual log rotation requested...")
        try:
            from src.utils.rotation import manual_rotate_logs

            if manual_rotate_logs():
                print("Log rotation completed successfully.")
                return 0
            else:
                print("Log rotation failed.")
                return 1
        except Exception as e:
            print(f"Error during manual log rotation: {str(e)}")
            return 1

    return -1  # No command-line action taken


def main() -> int:
    """Main entry point for the application."""
    # Check for command-line arguments first
    cmd_result = handle_command_line_args()
    if cmd_result != -1:
        return cmd_result

    # Run the normal application
    app = ALPApplication()
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
