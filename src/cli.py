"""
CLI Interface Module for ALP
Version: 1.0
Description: Command-line interface and menu system for ALP application
Separated from main.py for better code organization
"""

from getpass import getpass
from typing import Any, Dict

# Rich imports for dashboard
try:
    from rich.console import Console
    from rich.table import Table

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class ALPCLI:
    """
    Command-line interface for ALP application.

    Handles user interaction, menu display, and input validation.
    Separated from main application logic for better maintainability.
    """

    def __init__(self, config: Dict[str, Any], logger, security_manager):
        """Initialize CLI interface with dependencies."""
        self.config = config
        self.logger = logger
        self.security_manager = security_manager
        self.console = Console() if RICH_AVAILABLE else None

    def display_main_menu(self) -> None:
        """Display the main menu (Reduced - 6 options + exit)."""
        print("\n" + "=" * 60)
        print("MAIN MENU")
        print("=" * 60)
        print("\n1. Ingest & Process Documents")
        print("2. Chat with Knowledge Base")
        print("3. Show Dashboard")
        print("4. Settings & Configuration")
        print("5. Maintenance (Audit, Backup, Tuning, Files)")
        print("6. Vision Features Demo")
        print("0. Exit")
        print()

    def get_menu_choice(self) -> str:
        """Get and validate user menu choice."""
        while True:
            choice = input("Enter your choice: ").strip()
            if choice in ["0", "1", "2", "3", "4", "5", "6"]:
                return choice
            print("\n[FAIL] Invalid choice. Please enter a number between 0 and 6.")

    def display_maintenance_menu(self) -> None:
        """Display the maintenance submenu."""
        print("\n" + "=" * 60)
        print("MAINTENANCE MENU")
        print("=" * 60)
        print("\n1. Run Consistency Check (Audit)")
        print("2. Create Backup")
        print("3. Performance Tuning")
        print("4. System Health Check")
        print("5. View Failed Documents")
        print("6. Restore Files from Archive")
        print("0. Back to Main Menu")
        print()

    def get_maintenance_choice(self) -> str:
        """Get and validate maintenance menu choice."""
        while True:
            choice = input("Enter your choice: ").strip()
            if choice in ["0", "1", "2", "3", "4", "5", "6"]:
                return choice
            print("\n[FAIL] Invalid choice. Please enter a number between 0 and 6.")

    def handle_first_run_setup(self) -> bool:
        """
        Handle first-time setup (password creation).

        Returns:
            True if setup successful, False otherwise
        """
        print("\n" + "=" * 60)
        print("FIRST TIME SETUP")
        print("=" * 60)
        print("\nWelcome to Autonomous Learning Partner!")
        print("Before we begin, you need to set a master password.")
        print("\nPassword Requirements:")
        print("  - Minimum 8 characters")
        print("  - At least one uppercase letter")
        print("  - At least one lowercase letter")
        print("  - At least one digit")
        print("  - This password will protect your system")
        print("  - Keep it safe - it cannot be recovered if lost")
        print()

        max_attempts = 3
        for attempt in range(max_attempts):
            password = getpass(
                f"Enter master password (Attempt {attempt + 1}/{max_attempts}): "
            )

            if len(password) < 8:
                print("[FAIL] Password must be at least 8 characters")
                continue

            password_confirm = getpass("Confirm master password: ")

            if password != password_confirm:
                print("[FAIL] Passwords do not match")
                continue

            # Set master password
            if self.security_manager.set_master_password(password):
                print("\n[SUCCESS] Master password set successfully!")
                self.logger.info("Master password configured")
                return True
            else:
                print("[FAIL] Error setting password")
                return False

        print("\n[FAIL] Too many failed attempts")
        return False

    def handle_authentication(self) -> bool:
        """
        Authenticate the user with master password.

        Returns:
            True if authentication successful, False otherwise
        """
        print("\n" + "=" * 60)
        print("AUTHENTICATION REQUIRED")
        print("=" * 60)

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            password = getpass(
                f"\nEnter master password (Attempt {attempt}/{max_attempts}): "
            )

            if self.security_manager.authenticate(password):
                print("[SUCCESS] Authentication successful!")
                self.logger.info("User authenticated successfully")
                return True
            else:
                print("[FAIL] Authentication failed - incorrect password")
                self.logger.warning(f"Failed authentication attempt {attempt}")

        print("\n[FAIL] Maximum authentication attempts exceeded")
        self.logger.error("Authentication failed - max attempts exceeded")
        return False

    def display_ingestion_summary(
        self,
        success_count: int,
        failure_count: int,
        total_count: int,
        success_hashes: list,
    ) -> None:
        """Display ingestion summary with results."""
        print("\n" + "=" * 60)
        print("INGESTION SUMMARY")
        print("=" * 60)
        print(f"Total files: {total_count}")
        print(f"[PASS] Successful: {success_count}")
        print(f"[FAIL] Failed: {failure_count}")
        print("=" * 60)

        # Show audit results if any files were processed successfully
        if success_hashes:
            print("\n📊 Audit scores are displayed above for each document")
            print("   Check logs/audit_report.txt for detailed results")

        print("\n[PASS] Ingestion complete!")

    def get_chat_input(self) -> str:
        """Get and handle chat input from user."""
        print()
        question = input("You: ").strip()
        return question

    def display_chat_help(self) -> None:
        """Display chat help information."""
        print("\nTIPS FOR BETTER ANSWERS:")
        print("  - Ask specific questions about your documents")
        print("  - Be clear and concise")
        print("  - The system only answers from ingested documents")
        print("  - If answer not found, try rephrasing your question")

    def display_chat_welcome(self) -> None:
        """Display chat welcome message."""
        print("\n" + "=" * 60)
        print("Chat is ready! Ask questions about your documents.")
        print("Commands:")
        print("  - Type your question and press Enter")
        print("  - Type 'exit' or 'quit' to return to main menu")
        print("  - Type 'help' for tips")
        print("=" * 60)

    def display_settings(self) -> None:
        """Display current settings."""
        print("\n" + "=" * 60)
        print("CURRENT SETTINGS")
        print("=" * 60)

        model_config = self.config.get("model", {})
        rag_config = self.config.get("rag", {})
        vision_config = self.config.get("universal_ingestion", {}).get("vision", {})

        print(f"\nLLM Model: {model_config.get('llm_model_name', 'Not Set')}")
        print(f"Embedding Model: {model_config.get('embedding_model_name', 'Not Set')}")
        print(f"Device: {model_config.get('embedding_device', 'Not Set')}")
        print("\nRAG Settings:")
        print(f"  - Retrieval Top K: {rag_config.get('retrieval_top_k', 5)}")
        print(f"  - Strict Mode: {rag_config.get('strict_mode', True)}")
        print(f"  - Citations: {rag_config.get('include_citations', True)}")

        print("\nEnhanced Vision Settings:")
        print(f"  - Table Parsing: {vision_config.get('enable_table_parsing', False)}")
        print(
            f"  - Figure Descriptions: {vision_config.get('enable_figure_descriptions', False)}"
        )
        print(
            f"  - Smart Chunking: {vision_config.get('enable_smart_chunking', False)}"
        )
        print(
            f"  - Quality Metrics: {vision_config.get('enable_quality_metrics', False)}"
        )

    def display_extraction_quality(self, quality) -> None:
        """Display extraction quality metrics."""
        if quality is None:
            print("\n[FAIL] No document has been processed yet.")
            print("       Process a PDF with 'Ingest New Books' first.")
            return

        print("\n" + "=" * 60)
        print("DOCUMENT EXTRACTION QUALITY REPORT")
        print("=" * 60)

        # Confidence score with visual indicator
        confidence = quality.confidence_score
        if confidence >= 0.8:
            status = "[OK] High Quality"
        elif confidence >= 0.6:
            status = "[WARN] Medium Quality"
        else:
            status = "[FAIL] Low Quality - Review Recommended"

        print(f"\nOverall Confidence: {confidence:.1%} {status}")
        print(f"Pages with Content: {quality.pages_with_content}/{quality.total_pages}")

        if quality.tables_found > 0:
            print(
                f"Tables: {quality.tables_found} found, {quality.tables_parsed} parsed "
                + f"({quality.tables_parsed / quality.tables_found:.0%} success)"
            )
        else:
            print("Tables: None detected")

        if quality.images_found > 0:
            print(
                f"Images: {quality.images_found} found, {quality.images_described} described "
                + f"({quality.images_described / quality.images_found:.0%} success)"
            )
        else:
            print("Images: None detected")

        if quality.warnings:
            print("\n[WARN] Extraction Warnings:")
            for warning in quality.warnings:
                print(f"  - {warning}")

    def display_extracted_tables(self, tables) -> None:
        """Display extracted tables."""
        if not tables:
            print("\n[INFO] No tables extracted from last document.")
            print("       Process a PDF with tables using 'Ingest New Books'.")
            return

        print("\n" + "=" * 60)
        print(f"EXTRACTED TABLES ({len(tables)} found)")
        print("=" * 60)

        for i, table in enumerate(tables, 1):
            print(f"\nTable {i}:")
            print("-" * 40)

            if table.caption:
                print(f"Caption: {table.caption}")

            print(f"Headers: {', '.join(table.headers)}")
            print(f"Rows: {len(table.rows)}")

            # Display first few rows
            display_rows = min(3, len(table.rows))
            if display_rows > 0:
                print(f"\nPreview (first {display_rows} rows):")
                for j, row in enumerate(table.rows[:display_rows]):
                    row_str = " | ".join(str(cell) for cell in row)
                    print(f"  {j + 1}. {row_str}")

                if len(table.rows) > display_rows:
                    print(f"  ... and {len(table.rows) - display_rows} more rows")

    def prompt_continue(self) -> None:
        """Prompt user to press Enter to continue."""
        input("\nPress Enter to continue...")

    def display_error(self, message: str) -> None:
        """Display error message."""
        print(f"\n[FAIL] {message}")

    def display_success(self, message: str) -> None:
        """Display success message."""
        print(f"\n[PASS] {message}")

    def display_info(self, message: str) -> None:
        """Display info message."""
        print(f"\n[INFO] {message}")

    def confirm_action(self, prompt: str, default: bool = False) -> bool:
        """
        Get user confirmation for an action.

        Args:
            prompt: The prompt to display
            default: Default value if user just presses Enter

        Returns:
            True if user confirms, False otherwise
        """
        default_text = "Y/n" if default else "y/N"
        response = input(f"\n{prompt} ({default_text}): ").strip().lower()

        if not response:
            return default

        return response in ["y", "yes"]

    def select_document_from_list(self, docs: list) -> tuple:
        """
        Allow user to select a document from a list.

        Args:
            docs: List of (file_hash, source_file) tuples

        Returns:
            Tuple of (chosen_hash, chosen_source) or (None, None) if cancelled
        """
        if not docs:
            return None, None

        # Display options
        if self.console:
            table = Table(title="Select Document to Audit", show_header=True)
            table.add_column("Index", style="cyan", no_wrap=True, width=6)
            table.add_column("Source File", style="magenta")
            table.add_column("Hash (prefix)", style="green")
            for i, (fh, sf) in enumerate(docs, start=1):
                display_name = sf if sf else "Unknown"
                table.add_row(str(i), display_name, fh[:16] + "...")

            self.console.print(table)
        else:
            print("Select a document to audit:")
            for i, (fh, sf) in enumerate(docs, start=1):
                print(f"  {i}. {sf or 'Unknown'} ({fh[:16]}...)")

        # Get user choice with validation
        while True:
            choice = input("Enter document number (or 'q' to cancel): ").strip()
            if not choice:
                continue
            if choice.lower() in ("q", "quit", "exit"):
                return None, None
            if not choice.isdigit():
                print("Invalid input. Please enter a number.")
                continue

            idx = int(choice) - 1
            if idx < 0 or idx >= len(docs):
                print(f"Invalid selection. Choose a number between 1 and {len(docs)}")
                continue

            chosen_hash, chosen_source = docs[idx]
            return chosen_hash, chosen_source

    def select_audit_role(self) -> str:
        """
        Allow user to select audit role/depth level.

        Returns:
            String representing the selected role
        """
        if self.console:
            self.console.print("Select your Depth Level:")
            self.console.print("1. Beginner (Basic Overview)")
            self.console.print("2. Practical Application (How to use it)")
            self.console.print("3. Advanced (Deep Dive / Hard Questions)")
        else:
            print("Select your Depth Level:")
            print("1. Beginner (Basic Overview)")
            print("2. Practical Application (How to use it)")
            print("3. Advanced (Deep Dive / Hard Questions)")

        role_choice = input("Enter role number: ").strip()
        roles_map = {"1": "beginner", "2": "practical", "3": "advanced"}
        return roles_map.get(role_choice, "beginner")

    def display_performance_tuning_menu(self) -> str:
        """Display performance tuning menu and get user choice."""
        print("\n" + "=" * 60)
        print("PERFORMANCE TUNING (Week 10 - THE TUNER)")
        print("=" * 60)
        print("\n🏎️  Find the 'Sweet Spot' where Accuracy is high, Latency is low")
        print("\n1. Run Baseline Check (Current Performance)")
        print("2. Run Goldilocks Test (Chunk Size Tuning)")
        print("3. Run Latency Test (Max Tokens Tuning)")
        print("4. View Current Tuning Config")
        print("5. View Tuning Results Log")
        print("6. Run Full Automated Tuning Suite")
        print("0. Return to Main Menu")
        print()

        choice = input("Enter your choice: ").strip()
        return choice

    def prompt_config_change(self, config_key: str, new_value: any) -> None:
        """
        Prompt user to make a configuration change.

        Args:
            config_key: The configuration key to change
            new_value: The new value to set
        """
        print(f"\n{'=' * 60}")
        print("CONFIGURATION CHANGE REQUIRED")
        print(f"{'=' * 60}")
        print("\n1. Open config.yaml")
        print(f"2. Find '{config_key}'")
        print(f"3. Change it to: {new_value}")
        print("4. Save the file")

    def prompt_ready(self, test_name: str = "test") -> bool:
        """
        Prompt user to confirm they're ready for a test.

        Args:
            test_name: Name of the test being performed

        Returns:
            True if user is ready, False if they want to skip
        """
        ready = input(
            f"\nPress Enter when ready to {test_name} (or 's' to skip): "
        ).strip()
        return ready.lower() != "s"
