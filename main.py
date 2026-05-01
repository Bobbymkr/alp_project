"""
ALP Main Entry Point - Refactored
Version: 1.2.0 - CLI Arguments & Lazy Loading
Description: Clean, maintainable main entry point with separated concerns
Follows PROJECT RULES: Security First, User Authentication, Clean Code
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from typing import Any, TYPE_CHECKING

# Add src directory to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if TYPE_CHECKING:
    from src.business_logic import ALPBusinessLogic
    from src.cli import ALPCLI
    from src.performance_tuner import ALPPerformanceTuner
    from src.security import SecurityManager


class ALPApplication:
    """
    Main application class for the Autonomous Learning Partner.
    This is now a lightweight orchestrator that delegates to specialized modules.
    """

    def __init__(self) -> None:
        """Initialize the ALP application."""
        self.config: dict[str, Any] = None  # type: ignore[assignment]
        self.logger: logging.Logger = None  # type: ignore[assignment]
        self.security_manager: 'SecurityManager' = None  # type: ignore[assignment]
        self.authenticated: bool = False

        # Module instances
        self.cli: 'ALPCLI' = None  # type: ignore[assignment]
        self.business_logic: 'ALPBusinessLogic' = None  # type: ignore[assignment]
        self.performance_tuner: 'ALPPerformanceTuner' = None  # type: ignore[assignment]

    def initialize(self) -> bool:
        """
        Initialize the application and all modules.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Lazy import to avoid hanging the CLI when just parsing args
            from src.business_logic import ALPBusinessLogic
            from src.cli import ALPCLI
            from src.performance_tuner import ALPPerformanceTuner
            from src.security import SecurityManager
            from src.utils import ensure_directories_exist, load_config, setup_logging_advanced

            # Load configuration
            self.config = load_config()

            # Setup logging
            self.logger = setup_logging_advanced(self.config)
            self.logger.info("=" * 60)
            self.logger.info("ALP Application Starting...")
            self.logger.info("Version: 1.2.0 - CLI Arguments & Lazy Loading")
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
            if getattr(self, 'logger', None):
                self.logger.error(f"Initialization failed: {e}")
            return False

    def handle_first_run(self) -> bool:
        return self.cli.handle_first_run_setup()

    def authenticate_user(self) -> bool:
        return self.cli.handle_authentication()

    def run_main_loop(self) -> int:
        """Run the interactive main application loop."""
        while True:
            try:
                self.cli.display_main_menu()
                choice = self.cli.get_menu_choice()

                if choice == "0":
                    self.cli.display_success("Thank you for using ALP!")
                    return 0
                elif choice == "1":
                    self.business_logic.ingest_documents(self.cli)
                elif choice == "2":
                    self.business_logic.ingest_course(self.cli)
                elif choice == "3":
                    self.business_logic.chat_with_knowledge_base(self.cli)
                elif choice == "4":
                    self.business_logic.run_audit(self.cli)
                elif choice == "5":
                    self.business_logic.create_backup(self.cli, self.security_manager)
                elif choice == "6":
                    self.business_logic.show_dashboard(self.cli)
                elif choice == "7":
                    self.cli.display_settings()
                    self.cli.prompt_continue()
                elif choice == "8":
                    self.business_logic.manual_auto_pilot_test(self.cli)
                elif choice == "9":
                    self.performance_tuner.handle_performance_tuning_menu(self.cli)

            except KeyboardInterrupt:
                self.cli.display_success("\\nExiting ALP...")
                return 0
            except Exception as e:
                self.cli.display_error(f"An error occurred: {e}")
                self.logger.error(f"Error in main loop: {e}")
                self.cli.prompt_continue()

    def run(self, args: argparse.Namespace) -> int:
        """Run the complete application with given arguments."""
        # Skip authentication check for API since API has its own auth mechanism
        if getattr(args, 'api', False):
            import subprocess
            print("Starting ALP API Server...")
            return subprocess.call([sys.executable, "start_api.py"])

        # Only display banner for interactive mode unless specified otherwise
        if not (args.ingest_only or args.status or args.health or args.backup or args.restore):
            try:
                from src.utils import display_banner
                display_banner()
            except ImportError:
                pass

        if not self.initialize():
            print("Application initialization failed")
            return 1

        # Check authentication for CLI tasks
        if not self.config.get("security", {}).get("require_authentication", True):
            self.authenticated = True
        else:
            if not self.security_manager.get_security_status()["password_file_exists"]:
                if not self.handle_first_run():
                    self.cli.display_error("First-time setup failed")
                    return 1
                self.authenticated = True
            else:
                if not self.authenticate_user():
                    self.cli.display_error("Authentication failed")
                    return 1
                self.authenticated = True

        if not self.authenticated:
            self.cli.display_error("Not authenticated")
            return 1

        try:
            # Handle direct CLI commands
            if getattr(args, 'ingest_only', False):
                self.business_logic.ingest_documents(self.cli)
                return 0
            elif getattr(args, 'status', False) or getattr(args, 'health', False):
                self.business_logic.show_dashboard(self.cli)
                return 0
            elif getattr(args, 'backup', False):
                self.business_logic.create_backup(self.cli, self.security_manager)
                return 0
            elif getattr(args, 'restore', False):
                self.cli.display_info("Restore functionality is managed via the UI or by extracting backup zip to data folder manually.")
                return 0
            
            # Interactive loop if no specific command
            return self.run_main_loop()

        except Exception as e:
            self.logger.error(f"Fatal error in execution: {e}")
            self.cli.display_error(f"Fatal error: {e}")
            return 1

def handle_command_line_args() -> argparse.Namespace:
    """Parse command-line arguments and return the namespace."""
    parser = argparse.ArgumentParser(description="ALP - Autonomous Learning Partner")
    parser.add_argument(
        "--rotate-logs",
        action="store_true",
        help="Manually trigger auto-pilot log rotation for testing",
    )
    parser.add_argument(
        "--ingest-only",
        action="store_true",
        help="Process documents only and exit",
    )
    parser.add_argument(
        "--api",
        action="store_true",
        help="Start the API server",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="View system health and dashboard",
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="Alias for --status",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Create system backup",
    )
    parser.add_argument(
        "--restore",
        action="store_true",
        help="Restore system from backup",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point for the application."""
    # Fast argument parsing before any heavy ML imports
    args = handle_command_line_args()
    
    # Handle utility commands that don't need full app initialization
    if getattr(args, 'rotate_logs', False):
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

    # Run the normal application
    app = ALPApplication()
    return app.run(args)


if __name__ == "__main__":
    sys.exit(main())
