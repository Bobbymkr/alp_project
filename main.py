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

                # Handle menu choice
                if choice == "0":
                    # Exit
                    self.cli.display_success("Thank you for using ALP!")
                    return 0
                elif choice == "1":
                    # Ingest documents
                    self.business_logic.ingest_documents(self.cli)
                elif choice == "2":
                    # Chat with knowledge base
                    self.business_logic.chat_with_knowledge_base(self.cli)
                elif choice == "3":
                    # Run audit
                    self.business_logic.run_audit(self.cli)
                elif choice == "4":
                    # Create backup
                    self.business_logic.create_backup(self.cli, self.security_manager)
                elif choice == "5":
                    # Show dashboard
                    self.business_logic.show_dashboard(self.cli)
                elif choice == "6":
                    # Display settings
                    self.cli.display_settings()
                    self.cli.prompt_continue()
                elif choice == "7":
                    # Manual auto-pilot test
                    self.business_logic.manual_auto_pilot_test(self.cli)
                elif choice == "8":
                    # Performance tuning
                    self.performance_tuner.handle_performance_tuning_menu(self.cli)
                elif choice == "9":
                    # Multi-perspective chat
                    self.business_logic.perspective_chat(self.cli)
                elif choice == "10":
                    # Domain management
                    self.business_logic.manage_domains(self.cli)
                elif choice == "11":
                    # View conflicts
                    self.business_logic.view_conflicts(self.cli)

            except KeyboardInterrupt:
                self.cli.display_success("\nExiting ALP...")
                return 0
            except Exception as e:
                self.cli.display_error(f"An error occurred: {e}")
                self.logger.error(f"Error in main loop: {e}")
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
