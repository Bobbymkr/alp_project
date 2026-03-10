"""
CLI Interface Module for ALP
Version: 1.1 (Week 11 - Multi-Perspective Integration)
Description: Command-line interface and menu system for ALP application
Separated from main.py for better code organization
"""

from getpass import getpass
from typing import Any, Dict, List, Optional

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class ALPCLI:
    """
    Command-line interface for ALP application.

    Handles user interaction, menu display, and input validation.
    Separated from main application logic for better maintainability.
    """

    def __init__(self, config: Dict[str, Any], logger: Any, security_manager: Any) -> None:
        """Initialize CLI interface with dependencies."""
        self.config = config
        self.logger = logger
        self.security_manager = security_manager
        self.console = Console() if RICH_AVAILABLE else None

    def display_main_menu(self) -> None:
        """Display the main menu."""
        print("\n" + "=" * 60)
        print("MAIN MENU")
        print("=" * 60)
        print("\n1. Ingest New Books (Process PDFs)")
        print("2. Chat with Knowledge Base")
        print("3. Run Consistency Check (Audit)")
        print("4. Create Backup")
        print("5. Show Dashboard")
        print("6. Settings")
        print("7. Manual Auto-Pilot Test")
        print("8. Performance Tuning (Week 10)")
        print("9. Multi-Perspective Chat")
        print("10. Domain Management")
        print("11. View Conflicts")
        print("0. Exit")
        print()

    def get_menu_choice(self) -> str:
        """Get and validate user menu choice."""
        while True:
            choice = input("Enter your choice: ").strip()
            if choice in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"]:
                return choice
            print("\n[FAIL] Invalid choice. Please enter a number between 0 and 11.")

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

        print(f"\nLLM Model: {model_config.get('llm_model_name', 'Not Set')}")
        print(f"Embedding Model: {model_config.get('embedding_model_name', 'Not Set')}")
        print(f"Device: {model_config.get('embedding_device', 'Not Set')}")
        print("\nRAG Settings:")
        print(f"  - Retrieval Top K: {rag_config.get('retrieval_top_k', 5)}")
        print(f"  - Strict Mode: {rag_config.get('strict_mode', True)}")
        print(f"  - Citations: {rag_config.get('include_citations', True)}")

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

    # Aliases and helpers for service module compatibility
    show_error = display_error
    show_success = display_success
    show_info = display_info
    
    def display_warning(self, message: str) -> None:
        """Display warning message."""
        if self.console and RICH_AVAILABLE:
            self.console.print(f"\n[bold yellow]WARNING:[/bold yellow] [yellow]{message}[/yellow]")
        else:
            print(f"\n[WARN] {message}")
    show_warning = display_warning

    def display_header(self, message: str) -> None:
        """Display a header message."""
        if self.console and RICH_AVAILABLE:
            from rich.panel import Panel
            self.console.print("\n")
            self.console.print(Panel(f"[bold]{message}[/bold]", style="cyan"))
        else:
            print("\n" + "=" * 60)
            print(message)
            print("=" * 60)
    show_header = display_header

    def input_prompt(self, message: str) -> str:
        """Get input from user."""
        if self.console and RICH_AVAILABLE:
            self.console.print(message, end="")
            return input().strip()
        return input(message).strip()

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

    def prompt_config_change(self, config_key: str, new_value: Any) -> None:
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

    def display_perspective_chat_welcome(self) -> None:
        """Display welcome message for perspective chat."""
        print("\n" + "=" * 60)
        print("MULTI-PERSPECTIVE CHAT")
        print("=" * 60)
        print("\nThis mode provides balanced analysis with:")
        print("  - Multiple perspectives (pro/con/neutral)")
        print("  - Detected conflicts between viewpoints")
        print("  - Confidence scores per perspective")
        print("\nCommands:")
        print("  - Type your question and press Enter")
        print("  - Type 'exit' or 'quit' to return to main menu")
        print("  - Type 'domain <name>' to filter by domain")
        print("=" * 60)

    def get_perspective_chat_input(self) -> tuple:
        """Get perspective chat input with optional domain filter."""
        print()
        user_input = input("You: ").strip()

        if user_input.lower().startswith("domain "):
            domain = user_input[7:].strip()
            question = input(f"[Domain: {domain}] Question: ").strip()
            return question, domain

        return user_input, None

    def display_perspective_response(self, result: Dict[str, Any]) -> None:
        """Display multi-perspective response."""
        print("\n" + "-" * 60)

        synthesis = result.get("synthesis", "")
        print("\nSYNTHESIS:")
        print(synthesis)

        perspectives = result.get("perspectives", {})
        if perspectives:
            print("\nPERSPECTIVES:")
            for perspective_type, chunks in perspectives.items():
                if chunks:
                    count = len(chunks)
                    print(f"  [{perspective_type.upper()}] {count} source(s)")

        conflicts = result.get("conflicts", [])
        if conflicts:
            print(f"\n⚠️  CONFLICTS DETECTED: {len(conflicts)}")
            for conflict in conflicts[:3]:
                topic = conflict.get("topic", "Unknown")[:50]
                consensus = conflict.get("consensus_score", 0.5)
                print(f"  • {topic} (Consensus: {consensus:.0%})")

        confidences = result.get("confidences", {})
        if confidences:
            print("\nCONFIDENCE:")
            for perspective, confidence in sorted(
                confidences.items(), key=lambda x: x[1], reverse=True
            ):
                bar = "█" * int(confidence * 10)
                print(f"  {perspective:12} {bar} {confidence:.0%}")

        print("\n" + "-" * 60)

    def display_domain_menu(self) -> str:
        """Display domain management menu."""
        print("\n" + "=" * 60)
        print("DOMAIN MANAGEMENT")
        print("=" * 60)
        print("\n1. List All Domains")
        print("2. Create New Domain")
        print("3. View Domain Status")
        print("4. Add Source to Domain")
        print("5. Approve Pending Sources")
        print("0. Return to Main Menu")
        print()

        choice = input("Enter your choice: ").strip()
        return choice

    def display_domains_list(self, domains: List[Dict[str, Any]]) -> None:
        """Display list of domains."""
        if self.console and RICH_AVAILABLE:
            table = Table(title="Knowledge Domains", show_header=True)
            table.add_column("ID", style="cyan", width=15)
            table.add_column("Name", style="magenta", width=25)
            table.add_column("Status", style="green", width=12)
            table.add_column("Chunks", justify="right", width=8)
            table.add_column("Sources", justify="right", width=8)

            for domain in domains:
                table.add_row(
                    domain.get("domain_id", ""),
                    domain.get("name", ""),
                    domain.get("status", ""),
                    str(domain.get("total_chunks", 0)),
                    str(domain.get("sources_count", 0)),
                )

            self.console.print(table)
        else:
            print("\nKNOWLEDGE DOMAINS:")
            print("-" * 60)
            for domain in domains:
                print(
                    f"  {domain.get('domain_id'):15} | {domain.get('name'):25} | "
                    f"{domain.get('status'):12} | {domain.get('total_chunks', 0)} chunks"
                )

    def get_domain_creation_input(self) -> Optional[Dict[str, str]]:
        """Get input for creating a new domain."""
        print("\n" + "-" * 60)
        print("CREATE NEW DOMAIN")
        print("-" * 60)

        domain_id = input("Domain ID (lowercase, no spaces): ").strip()
        if not domain_id:
            return None

        name = input("Domain Name: ").strip()
        if not name:
            return None

        description = input("Description (optional): ").strip()

        return {
            "domain_id": domain_id.lower().replace(" ", "_"),
            "name": name,
            "description": description,
        }

    def get_domain_source_input(self) -> Optional[Dict[str, str]]:
        """Get input for adding a source to a domain."""
        print("\n" + "-" * 60)
        print("ADD SOURCE TO DOMAIN")
        print("-" * 60)

        domain_id = input("Domain ID: ").strip()
        if not domain_id:
            return None

        print("\nSource Types: arxiv, youtube, pdf, web, audio, video")
        source_type = input("Source Type: ").strip().lower()
        if not source_type:
            return None

        url_or_path = input("URL or File Path: ").strip()
        if not url_or_path:
            return None

        title = input("Title: ").strip()
        author = input("Author/Channel (optional): ").strip()

        return {
            "domain_id": domain_id,
            "source_type": source_type,
            "url_or_path": url_or_path,
            "title": title or "Untitled",
            "author_or_channel": author or "Unknown",
        }

    def display_domain_status(self, domain: Dict[str, Any]) -> None:
        """Display detailed domain status."""
        if self.console and RICH_AVAILABLE:
            self.console.print(
                Panel(
                    f"[bold]{domain.get('name', 'Unknown')}[/bold]\n"
                    f"ID: {domain.get('domain_id', '')}\n"
                    f"Status: {domain.get('status', '')}\n"
                    f"Chunks: {domain.get('total_chunks', 0)}\n"
                    f"Sources: {domain.get('sources_count', 0)}\n"
                    f"Conflicts: {domain.get('conflict_clusters', 0)}",
                    title="Domain Status",
                )
            )
        else:
            print("\n" + "-" * 60)
            print(f"DOMAIN: {domain.get('name', 'Unknown')}")
            print("-" * 60)
            print(f"  ID: {domain.get('domain_id', '')}")
            print(f"  Status: {domain.get('status', '')}")
            print(f"  Total Chunks: {domain.get('total_chunks', 0)}")
            print(f"  Sources: {domain.get('sources_count', 0)}")
            print(f"  Conflict Clusters: {domain.get('conflict_clusters', 0)}")

        perspectives = domain.get("perspectives_breakdown", {})
        if perspectives:
            print("\n  Perspective Breakdown:")
            for perspective, count in perspectives.items():
                print(f"    - {perspective}: {count}")

    def display_conflicts_menu(self) -> str:
        """Display conflicts viewing menu."""
        print("\n" + "=" * 60)
        print("CONFLICT VIEWER")
        print("=" * 60)
        print("\n1. List All Conflicts")
        print("2. View Conflict Details")
        print("3. Filter by Domain")
        print("0. Return to Main Menu")
        print()

        choice = input("Enter your choice: ").strip()
        return choice

    def display_conflicts_list(self, conflicts: List[Dict[str, Any]]) -> None:
        """Display list of conflicts."""
        if not conflicts:
            print("\n[INFO] No conflicts detected yet.")
            return

        if self.console and RICH_AVAILABLE:
            table = Table(title="Detected Conflicts", show_header=True)
            table.add_column("ID", style="cyan", width=20)
            table.add_column("Topic", style="magenta", width=40)
            table.add_column("Domain", width=12)
            table.add_column("Consensus", justify="right", width=10)

            for conflict in conflicts:
                consensus = conflict.get("consensus_score", 0.5)
                consensus_str = f"{consensus:.0%}"
                table.add_row(
                    conflict.get("cluster_id", "")[:20],
                    conflict.get("topic", "")[:40],
                    conflict.get("domain", ""),
                    consensus_str,
                )

            self.console.print(table)
        else:
            print("\nDETECTED CONFLICTS:")
            print("-" * 60)
            for conflict in conflicts:
                topic = conflict.get("topic", "Unknown")[:40]
                consensus = conflict.get("consensus_score", 0.5)
                print(f"  {topic:40} | Consensus: {consensus:.0%}")

    def display_conflict_detail(self, conflict: Dict[str, Any]) -> None:
        """Display detailed conflict information."""
        print("\n" + "=" * 60)
        print("CONFLICT DETAILS")
        print("=" * 60)

        print(f"\nTopic: {conflict.get('topic', 'Unknown')}")
        print(f"Domain: {conflict.get('domain', 'General')}")
        print(f"Created: {conflict.get('created_at', 'Unknown')}")

        print("\nCONSENSUS ANALYSIS:")
        consensus = conflict.get("consensus_score", 0.5)
        bar_length = int(consensus * 20)
        print(f"  [{'█' * bar_length}{'░' * (20 - bar_length)}] {consensus:.0%}")

        pro_strength = conflict.get("pro_strength", 0)
        con_strength = conflict.get("con_strength", 0)
        print(f"\n  Pro Strength: {pro_strength:.2f}")
        print(f"  Con Strength: {con_strength:.2f}")

        pro_chunks = conflict.get("pro_chunks", [])
        con_chunks = conflict.get("con_chunks", [])
        print(f"\nCHUNKS:")
        print(f"  Supporting (Pro): {len(pro_chunks)}")
        print(f"  Opposing (Con): {len(con_chunks)}")

        print("\n" + "-" * 60)
