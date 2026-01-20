"""
ALP Main Entry Point
Version: 1.0.1 - Fixed first-run authentication flow
Description: Entry point with security check and interactive menu
Follows PROJECT RULES: Security First, User Authentication
"""

import sys
import os
import logging
import importlib
from getpass import getpass
from typing import Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime

# Rich imports for dashboard
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich.align import Align

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich.align import Align

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    logging.warning("Rich not available. Dashboard will not work.")

# Add src directory to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.utils import (
    load_config,
    setup_logging_advanced,
    ensure_directories_exist,
    display_banner,
)
from src.security import SecurityManager
from src.utils import count_files_in_directory, calculate_file_hash


class ALPApplication:
    """
    Main application class for the Autonomous Learning Partner.
    """

    def __init__(self):
        """Initialize the ALP application."""
        self.config: Optional[Dict[str, Any]] = None
        self.logger: Optional[logging.Logger] = None
        self.security_manager: Optional[SecurityManager] = None
        self.authenticated: bool = False

    def initialize(self) -> bool:
        """
        Initialize the application.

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
            self.logger.info("=" * 60)

            # Ensure all directories exist
            ensure_directories_exist(self.config)
            self.logger.info("Directory structure verified")

            # Initialize security manager
            self.security_manager = SecurityManager(self.config)
            self.logger.info("Security manager initialized")

            return True

        except Exception as e:
            print(f"Error during initialization: {e}")
            if self.logger:
                self.logger.error(f"Initialization failed: {e}")
            return False

    def handle_first_run(self) -> bool:
        """
        Handle first-time setup (password creation).

        Returns:
            True if setup successful, False otherwise
        """
        assert self.security_manager is not None
        print("\n" + "=" * 60)
        print("FIRST TIME SETUP")
        print("=" * 60)
        print("\nWelcome to Autonomous Learning Partner!")
        print("Before we begin, you need to set a master password.")
        print("\nPassword Requirements:")
        print("  - Minimum 8 characters")
        print("  - This password will protect your system")
        print("  - Keep it safe - it cannot be recovered if lost")
        print()

        max_attempts = 3
        for attempt in range(max_attempts):
            password = getpass.getpass(
                f"Enter master password (Attempt {attempt + 1}/{max_attempts}): "
            )

            if len(password) < 8:
                print("[FAIL] Password must be at least 8 characters")
                continue

            password_confirm = getpass.getpass("Confirm master password: ")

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

        print("\n[FAIL] Too many failed attempts")
        return False

    def authenticate_user(self) -> bool:
        """
        Authenticate the user with master password.

        Returns:
            True if authentication successful, False otherwise
        """
        assert self.security_manager is not None
        assert self.logger is not None
        print("\n" + "=" * 60)
        print("AUTHENTICATION REQUIRED")
        print("=" * 60)

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            password = getpass.getpass(
                f"\nEnter master password (Attempt {attempt}/{max_attempts}): "
            )

            if self.security_manager.authenticate(password):
                print("[SUCCESS] Authentication successful!")
                self.logger.info("User authenticated successfully")
                self.authenticated = True
                return True
            else:
                print("[FAIL] Authentication failed - incorrect password")
                self.logger.warning(f"Failed authentication attempt {attempt}")

        print("\n[FAIL] Maximum authentication attempts exceeded")
        self.logger.error("Authentication failed - max attempts exceeded")
        return False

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
        print("7. Performance Tuning (Week 10)")
        print("0. Exit")
        print()

    def handle_menu_choice(self, choice: str) -> bool:
        """
        Handle user's menu choice.

        Args:
            choice: User's menu selection

        Returns:
            True to continue, False to exit
        """
        if choice == "0":
            return False
        elif choice == "1":
            self.ingest_books()
        elif choice == "2":
            self.chat_with_knowledge_base()
        elif choice == "3":
            self.run_user_audit()
        elif choice == "4":
            self.create_backup()
        elif choice == "5":
            self.show_dashboard()
        elif choice == "6":
            self.display_settings()
        elif choice == "7":
            self.run_performance_tuning()
        else:
            print("\n[FAIL] Invalid choice. Please try again.")

        return True

    def ingest_books(self) -> None:
        """Process PDFs from data/new_books directory."""
        assert self.config is not None
        assert self.logger is not None
        print("\n" + "=" * 60)
        print("INGEST NEW BOOKS")
        print("=" * 60)

        new_books_dir = self.config.get("paths", {}).get(
            "new_books_dir", "data/new_books"
        )

        # Check for PDFs
        pdf_count = count_files_in_directory(new_books_dir)

        if pdf_count == 0:
            print(f"\n[FAIL] No PDF files found in {new_books_dir}")
            print("Please add PDF files to the directory and try again.")
            return

        print(f"\nFound {pdf_count} PDF file(s) to process")
        print("\nStarting ingestion pipeline...")
        print("=" * 60)

        from src.ingest import IngestionOrchestrator

        # Initialize orchestrator
        orchestrator = IngestionOrchestrator(self.config, self.logger)

        # Get list of PDFs
        pdf_files = []
        for filename in os.listdir(new_books_dir):
            if filename.lower().endswith(".pdf"):
                pdf_files.append(os.path.join(new_books_dir, filename))

        # Process each PDF
        success_count = 0
        failure_count = 0
        success_hashes = []

        for pdf_path in pdf_files:
            print(f"\n📄 Processing: {os.path.basename(pdf_path)}")
            print("-" * 60)

            try:
                result = orchestrator.process_single_file(pdf_path)

                if result.success:
                    print(f"[PASS] Success!")
                    print(f"  - Chunks created: {result.chunks_created}")
                    print(f"  - Processing time: {result.processing_time:.2f}s")
                    success_count += 1

                    # Store hash for audit
                    try:
                        file_hash = calculate_file_hash(pdf_path)
                        success_hashes.append((file_hash, os.path.basename(pdf_path)))
                    except Exception as e:
                        self.logger.warning(
                            f"Could not calculate hash for {pdf_path}: {e}"
                        )
                else:
                    print(f"[FAIL] Failed: {result.error_message}")
                    failure_count += 1

            except Exception as e:
                print(f"[FAIL] Unexpected error: {e}")
                self.logger.error(f"Unexpected error processing {pdf_path}: {e}")
                failure_count += 1

        # Summary
        print("\n" + "=" * 60)
        print("INGESTION SUMMARY")
        print("=" * 60)
        print(f"Total files: {pdf_count}")
        print(f"[PASS] Successful: {success_count}")
        print(f"[FAIL] Failed: {failure_count}")
        print("=" * 60)

        # Show audit results if any files were processed successfully
        if success_hashes:
            print("\n📊 Audit scores are displayed above for each document")
            print("   Check logs/audit_report.txt for detailed results")

        print("\n[PASS] Ingestion complete!")
        input("\nPress Enter to continue...")

    def create_backup(self) -> None:
        """Create a backup of the database."""
        assert self.config is not None
        assert self.security_manager is not None
        print("\n[Creating Backup...]")

        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            print("[FAIL] No database found to backup")
            return

        backup_path = self.security_manager.create_backup(
            chroma_db_dir, "chroma_db_backup"
        )

        if backup_path:
            print(f"[PASS] Backup created successfully: {backup_path}")

            # Cleanup old backups
            max_backups = self.config.get("backup", {}).get("max_backup_count", 5)
            self.security_manager.cleanup_old_backups(max_backups)
        else:
            print("[FAIL] Backup failed")

    def show_dashboard(self) -> None:
        """
        Display the Master Dashboard with UI/UX best practices using Rich.
        This replaces the basic statistics display with a professional dashboard.
        """
        if not RICH_AVAILABLE:
            print("\n[FAIL] Rich library not available. Cannot display dashboard.")
            print("Please install Rich: pip install rich")
            return
        assert self.logger is not None

        from src.analytics import get_system_health, run_latency_test

        console = Console()

        try:
            # Import analytics engine
            # Clear screen for better UX
            console.clear()

            # 1. Load System Health Data
            health = get_system_health("config.yaml", self.logger)

            # Handle error cases
            if "error" in health:
                console.print(
                    f"[red]Error loading system data: {health['error']}[/red]"
                )
                input("\nPress Enter to continue...")
                return

            # 2. Run Performance Tests (if documents exist)
            latency_data = {
                "retrieval_time": 0.0,
                "generation_time": 0.0,
                "total_time": 0.0,
            }
            if health.get("document_count", 0) > 0:
                console.print("[yellow]Running performance tests...[/yellow]")
                latency_data = run_latency_test(
                    "What is this system about?", "config.yaml", self.logger
                )

            # 3. Create the Main Dashboard Table
            table = Table(
                title="🚀 ALP SYSTEM DASHBOARD",
                show_header=True,
                header_style="bold magenta",
                border_style="blue",
                title_style="bold cyan",
                box=None,
            )

            # 4. Define Table Structure
            table.add_column("METRIC", style="cyan", no_wrap=True, width=20)
            table.add_column("VALUE", style="green", justify="right", width=25)
            table.add_column("STATUS", style="white", justify="center", width=15)

            # 5. Add System Information Rows
            # Row 1: AI Model Status
            model_name = health.get("model_name", "Unknown")
            if model_name != "Unknown":
                model_display = (
                    model_name.split("/")[-1] if "/" in model_name else model_name
                )
                model_status = "🟢 ONLINE"
            else:
                model_display = "Not Configured"
                model_status = "🔴 OFFLINE"
            table.add_row("AI Model", model_display, model_status)

            # Row 2: Device Mode
            device = health.get("device", "Unknown")
            device_status = (
                "🟢 GPU"
                if device == "cuda"
                else "🟡 CPU"
                if device == "cpu"
                else "⚪ Unknown"
            )
            table.add_row("Device Mode", device.upper(), device_status)

            # Row 3: Database Size
            db_size = health.get("db_size_mb", 0)
            if db_size > 0:
                if db_size > 1000:
                    size_display = f"{db_size / 1024:.2f} GB"
                else:
                    size_display = f"{db_size} MB"
                db_status = "🟢 HEALTHY" if db_size < 5000 else "🟡 LARGE"
            else:
                size_display = "0 MB"
                db_status = "🟡 EMPTY"
            table.add_row("Database Size", size_display, db_status)

            # Row 4: Document Count
            doc_count = health.get("document_count", 0)
            if doc_count > 0:
                doc_display = f"{doc_count:,} chunks"  # Format with commas
                doc_status = "🟢 READY"
            else:
                doc_display = "0 chunks"
                doc_status = "🟡 EMPTY"
            table.add_row("Loaded Documents", doc_display, doc_status)

            # Row 5: Collection Count
            collection_count = health.get("collection_count", 0)
            table.add_row(
                "Collections",
                str(collection_count),
                "🟢 OK" if collection_count > 0 else "🟡 NONE",
            )

            # Row 6: System Memory
            if health.get("system_memory_mb", 0) > 0:
                memory_mb = health.get("system_memory_mb", 0)
                if memory_mb > 1024:
                    memory_display = f"{memory_mb / 1024:.1f} GB"
                else:
                    memory_display = f"{memory_mb} MB"
                memory_status = "🟡 NORMAL" if memory_mb < 8000 else "🔴 HIGH"
            else:
                memory_display = "Unknown"
                memory_status = "⚪ N/A"
            table.add_row("System Memory", memory_display, memory_status)

            # Row 7: CPU Usage
            cpu_usage = health.get("cpu_usage_percent", 0)
            if cpu_usage > 0:
                cpu_display = f"{cpu_usage:.1f}%"
                cpu_status = (
                    "🟢 LOW"
                    if cpu_usage < 50
                    else "🟡 MEDIUM"
                    if cpu_usage < 80
                    else "🔴 HIGH"
                )
            else:
                cpu_display = "Unknown"
                cpu_status = "⚪ N/A"
            table.add_row("CPU Usage", cpu_display, cpu_status)

            # Row 8: Retrieval Speed
            retrieval_time = latency_data.get("retrieval_time", 0)
            if retrieval_time > 0:
                retrieval_display = f"{retrieval_time:.3f}s"
                retrieval_status = (
                    "🟢 FAST"
                    if retrieval_time < 1
                    else "🟡 OK"
                    if retrieval_time < 2
                    else "🔴 SLOW"
                )
            else:
                retrieval_display = "N/A"
                retrieval_status = "⚪ NO DATA"
            table.add_row("Retrieval Speed", retrieval_display, retrieval_status)

            # Row 9: Generation Speed
            generation_time = latency_data.get("generation_time", 0)
            if generation_time > 0:
                gen_display = f"{generation_time:.1f}s"
                gen_status = (
                    "🟢 FAST"
                    if generation_time < 5
                    else "🟡 OK"
                    if generation_time < 20
                    else "🔴 SLOW"
                )
            else:
                gen_display = "N/A"
                gen_status = "⚪ NO DATA"
            table.add_row("Generation Speed", gen_display, gen_status)

            # Row 10: Total Latency
            total_time = latency_data.get("total_time", 0)
            if total_time > 0:
                total_display = f"{total_time:.1f}s"
                total_status = (
                    "🟢 FAST"
                    if total_time < 10
                    else "🟡 OK"
                    if total_time < 30
                    else "🔴 SLOW"
                )
            else:
                total_display = "N/A"
                total_status = "⚪ NO DATA"
            table.add_row("Total Latency", total_display, total_status)

            # Row 11: Overall Status
            overall_status = health.get("status", "Unknown")
            status_badges = {
                "Healthy": "🟢 SYSTEM HEALTHY",
                "Empty": "🟡 SYSTEM EMPTY",
                "Misconfigured": "🟠 MISCONFIGURED",
                "Critical": "🔴 CRITICAL",
                "Unknown": "⚪ STATUS UNKNOWN",
            }
            overall_display = status_badges.get(overall_status, "⚪ UNKNOWN")
            table.add_row(
                "System Status",
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                overall_display,
            )

            # 6. Create Performance Summary Panel (if we have latency data)
            if total_time > 0:
                performance_text = Text()
                performance_text.append("PERFORMANCE ANALYSIS\n", style="bold cyan")
                performance_text.append(
                    f"• Retrieval accounts for {retrieval_time / total_time * 100:.1f}% of total time\n",
                    style="green",
                )
                performance_text.append(
                    f"• Generation accounts for {generation_time / total_time * 100:.1f}% of total time\n",
                    style="yellow",
                )

                if total_time > 30:
                    performance_text.append(
                        "• ⚠️  Total latency is HIGH (>30s)\n", style="red"
                    )
                    performance_text.append(
                        "• 💡 Consider GPU acceleration\n", style="blue"
                    )
                elif total_time > 10:
                    performance_text.append(
                        "• ⚡ Latency is ACCEPTABLE (10-30s)\n", style="yellow"
                    )
                else:
                    performance_text.append(
                        "• 🚀 Latency is EXCELLENT (<10s)\n", style="green"
                    )

                performance_panel = Panel(
                    performance_text,
                    title="📊 PERFORMANCE INSIGHTS",
                    border_style="cyan",
                    padding=(1, 2),
                )
            else:
                no_data_text = Text(
                    "No performance data available.\nIngest documents and run a chat query to see performance metrics.",
                    style="yellow",
                )
                performance_panel = Panel(
                    no_data_text,
                    title="📊 PERFORMANCE INSIGHTS",
                    border_style="yellow",
                    padding=(1, 2),
                )

            # 7. Wrap Main Table in Panel
            main_panel = Panel(
                Align.center(table),
                title="🎛️ DASHBOARD CONTROL CENTER",
                border_style="bold white",
                padding=(1, 2),
            )

            # 8. Display Everything
            console.print(main_panel)
            console.print()  # Add spacing
            console.print(performance_panel)

            # 9. Add Footer with Instructions
            footer_text = Text()
            footer_text.append("💡 ", style="cyan")
            footer_text.append("Tips: ", style="bold")
            footer_text.append("Generation speed improves with GPU | ", style="white")
            footer_text.append("Database size affects memory usage | ", style="white")
            footer_text.append("Press Enter to return to menu", style="green")

            console.print(Align.center(footer_text))

        except Exception as e:
            console.print(f"[red]Error displaying dashboard: {e}[/red]")
            self.logger.error(f"Dashboard error: {e}", exc_info=True)

        finally:
            # Always wait for user input before returning to menu
            input("\nPress Enter to return to main menu...")

    def chat_with_knowledge_base(self) -> None:
        """Interactive chat with the knowledge base using RAG."""
        assert self.config is not None
        assert self.logger is not None
        print("\n" + "=" * 60)
        print("CHAT WITH KNOWLEDGE BASE")
        print("=" * 60)
        from src.chat import create_chat_engine

        # Check if database exists
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            print("\n[FAIL] No knowledge base found!")
            print("Please ingest documents first (Option 1: Ingest New Books)")
            input("\nPress Enter to continue...")
            return

        print("\n⏳ Initializing chat engine...")
        print("This may take a few minutes on first run (downloading model)...")
        print()

        # Create chat engine
        chat_engine = create_chat_engine(self.config, self.logger)

        if not chat_engine:
            print("\n[FAIL] Failed to initialize chat engine")
            print("Check logs for details")
            input("\nPress Enter to continue...")
            return

        # Interactive chat loop
        print("\n" + "=" * 60)
        print("Chat is ready! Ask questions about your documents.")
        print("Commands:")
        print("  - Type your question and press Enter")
        print("  - Type 'exit' or 'quit' to return to main menu")
        print("  - Type 'help' for tips")
        print("=" * 60)

        while True:
            try:
                # Get user question
                print()
                question = input("You: ").strip()

                # Handle commands
                if not question:
                    continue

                if question.lower() in ["exit", "quit", "q"]:
                    print("\n[PASS] Returning to main menu...")
                    break

                if question.lower() == "help":
                    print("\nTIPS FOR BETTER ANSWERS:")
                    print("  - Ask specific questions about your documents")
                    print("  - Be clear and concise")
                    print("  - The system only answers from ingested documents")
                    print("  - If answer not found, try rephrasing your question")
                    continue

                # Ask question
                print("\nALP: ", end="", flush=True)
                result = chat_engine.ask_question(question)

                # Display formatted response
                if result["success"]:
                    print()
                    print(chat_engine.format_response(result))
                else:
                    print(f"\n[FAIL] Error: {result['answer']}")

            except KeyboardInterrupt:
                print("\n\n[PASS] Chat interrupted. Returning to main menu...")
                break
            except Exception as e:
                print(f"\n[FAIL] Error: {e}")
                self.logger.error(f"Error in chat loop: {e}")

        print()
        input("Press Enter to continue...")

    def display_settings(self) -> None:
        """Display current settings."""
        assert self.config is not None
        print("\n" + "=" * 60)
        print("CURRENT SETTINGS")
        print("=" * 60)

        model_config = self.config.get("model", {})
        rag_config = self.config.get("rag", {})

        print(f"\nLLM Model: {model_config.get('llm_model_name', 'Not Set')}")
        print(f"Embedding Model: {model_config.get('embedding_model_name', 'Not Set')}")
        print(f"Device: {model_config.get('embedding_device', 'Not Set')}")
        print(f"\nRAG Settings:")
        print(f"  - Retrieval Top K: {rag_config.get('retrieval_top_k', 5)}")
        print(f"  - Strict Mode: {rag_config.get('strict_mode', True)}")
        print(f"  - Citations: {rag_config.get('include_citations', True)}")

    def run_performance_tuning(self) -> None:
        """
        Week 10: THE TUNER - Performance Optimization & Metrics.

        Interactive menu for running performance tests and tuning parameters.
        Implements "Race Mechanics" approach to find sweet spot.
        """
        if self.config is None:
            raise RuntimeError("Configuration not initialized")
        if self.logger is None:
            raise RuntimeError("Logger not initialized")

        console = Console() if RICH_AVAILABLE else None

        # Check if database exists
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            print("\n[FAIL] No knowledge base found!")
            print("Please ingest documents first (Option 1: Ingest New Books)")
            input("\nPress Enter to continue...")
            return

        while True:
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

            if choice == "0":
                break
            elif choice == "1":
                self._run_baseline_check(console)
            elif choice == "2":
                self._run_chunk_size_test(console)
            elif choice == "3":
                self._run_max_tokens_test(console)
            elif choice == "4":
                self._show_tuning_config(console)
            elif choice == "5":
                self._view_tuning_log(console)
            elif choice == "6":
                self._run_automated_tuning(console)
            else:
                print("\n[FAIL] Invalid choice. Please try again.")

    def _run_baseline_check(self, console: Any) -> None:
        """Run baseline performance check."""
        assert self.logger is not None

        from src.analytics import run_precise_latency_test, get_tuning_config

        print("\n" + "-" * 60)
        print("BASELINE CHECK - Measuring Current Performance")
        print("-" * 60)

        # Show current config
        tuning_config = get_tuning_config("config.yaml", self.logger)
        print(f"\nCurrent Settings:")
        print(f"  • Chunk Size: {tuning_config.get('chunk_size', 'Unknown')}")
        print(f"  • Max Tokens: {tuning_config.get('max_tokens', 'Unknown')}")
        print(f"  • Device: {tuning_config.get('device', 'Unknown')}")

        print("\n⏳ Running performance test...")
        print("   (This may take 30-60 seconds on CPU)")

        # Run test
        result = run_precise_latency_test(
            "What is this document about?", "config.yaml", self.logger
        )

        if not result.get("success"):
            print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown error')}")
            input("\nPress Enter to continue...")
            return

        timings = result.get("timings", {})
        quality = result.get("quality", {})
        vulnerabilities = result.get("vulnerabilities", [])

        # Display results
        print("\n" + "=" * 60)
        print("BASELINE RESULTS")
        print("=" * 60)

        retrieval_time = timings.get("retrieval_time", 0)
        generation_time = timings.get("generation_time", 0)
        total_time = timings.get("total_time", 0)

        # Retrieval assessment
        if retrieval_time < 1:
            retrieval_status = "🟢 FAST (<1s)"
        elif retrieval_time < 2:
            retrieval_status = "🟡 OK (1-2s)"
        else:
            retrieval_status = "🔴 SLOW (>2s)"

        # Generation assessment
        if generation_time < 30:
            generation_status = "🟢 FAST (<30s)"
        elif generation_time < 60:
            generation_status = "🟡 OK (30-60s)"
        else:
            generation_status = "🔴 SLOW (>60s)"

        print(f"\n📊 Retrieval Time: {retrieval_time:.3f}s {retrieval_status}")
        print(f"📊 Generation Time: {generation_time:.1f}s {generation_status}")
        print(f"📊 Total Time: {total_time:.1f}s")
        print(f"📊 Quality Rating: {quality.get('rating', 'Unknown')}")
        print(f"📊 Answer Complete: {'Yes' if quality.get('is_complete') else 'No'}")

        # Show vulnerabilities
        if vulnerabilities:
            print("\n⚠️  VULNERABILITIES DETECTED:")
            for vuln in vulnerabilities:
                print(f"   • {vuln}")
        else:
            print("\n[PASS] No vulnerabilities detected")

        # Target assessment
        print("\n" + "-" * 60)
        print("TARGET ASSESSMENT (CPU Baseline)")
        print("-" * 60)
        print(
            f"  Retrieval Target: < 1 second {'[PASS]' if retrieval_time < 1 else '[FAIL]'}"
        )
        print(
            f"  Generation Target: < 60 seconds {'[PASS]' if generation_time < 60 else '[FAIL]'}"
        )
        print(
            f"  Quality Target: Good or better {'[PASS]' if quality.get('rating') in ['Good', 'Excellent'] else '[FAIL]'}"
        )

        input("\nPress Enter to continue...")

    def _run_chunk_size_test(self, console: Any) -> None:
        """Run Goldilocks test for chunk size tuning."""
        assert self.logger is not None

        from src.analytics import run_precise_latency_test, log_tuning_result

        print("\n" + "-" * 60)
        print("GOLDILOCKS TEST - Chunk Size Tuning")
        print("-" * 60)
        print("\nThis test helps find the optimal chunk_size.")
        print("  • 256 (Small): Fast, but might miss context")
        print("  • 512 (Medium): Usually the 'Sweet Spot'")
        print("  • 1024 (Large): Slow, but more context")
        print("\n⚠️  Note: This test requires manual config.yaml changes")
        print("   between tests. We'll guide you through it.")

        test_values = [256, 512, 1024]
        results = []

        for chunk_size in test_values:
            print(f"\n{'=' * 60}")
            print(f"TEST: chunk_size = {chunk_size}")
            print(f"{'=' * 60}")
            print(f"\n1. Open config.yaml")
            print(f"2. Find 'chunk_size' under 'text_processing'")
            print(f"3. Change it to: {chunk_size}")
            print(f"4. Save the file")

            ready = input(
                f"\nPress Enter when ready to test chunk_size={chunk_size} (or 's' to skip): "
            ).strip()

            if ready.lower() == "s":
                print(f"Skipping chunk_size={chunk_size}")
                continue

            print(f"\n⏳ Running test with chunk_size={chunk_size}...")

            # Reload config
            self.config = load_config()

            result = run_precise_latency_test(
                "What is this document about?", "config.yaml", self.logger
            )

            if result.get("success"):
                timings = result.get("timings", {})
                quality = result.get("quality", {})

                total_time = timings.get("total_time", 0)
                rating = quality.get("rating", "Unknown")

                print(f"\n[PASS] Result: Time={total_time:.1f}s | Quality={rating}")

                results.append(
                    {"chunk_size": chunk_size, "time": total_time, "quality": rating}
                )

                # Log result
                log_tuning_result(
                    "CHUNK_SIZE",
                    "chunk_size",
                    chunk_size,
                    timings,
                    rating,
                    "",
                    "config.yaml",
                    self.logger,
                )
            else:
                print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown')}")

        # Summary
        if results:
            print("\n" + "=" * 60)
            print("GOLDILOCKS TEST SUMMARY")
            print("=" * 60)
            for r in results:
                print(
                    f"  chunk_size={r['chunk_size']}: Time={r['time']:.1f}s | Quality={r['quality']}"
                )

            # Recommendation
            good_results = [r for r in results if r["quality"] in ["Good", "Excellent"]]
            if good_results:
                fastest = min(good_results, key=lambda x: x["time"])
                print(f"\n💡 RECOMMENDATION: Use chunk_size={fastest['chunk_size']}")
                print(f"   (Fastest with Good/Excellent quality)")

        input("\nPress Enter to continue...")

    def _run_max_tokens_test(self, console: Any) -> None:
        """Run latency test for max_tokens tuning."""
        assert self.logger is not None

        from src.analytics import run_precise_latency_test, log_tuning_result

        print("\n" + "-" * 60)
        print("LATENCY TEST - Max Tokens Tuning")
        print("-" * 60)
        print("\nThis test helps find the optimal max_tokens.")
        print("  • 256: Very short answers, fastest")
        print("  • 512: Quick answers (recommended for MVP)")
        print("  • 1024: Detailed answers, slower")
        print("\n⚠️  Note: This test requires manual config.yaml changes")

        test_values = [256, 512, 1024]
        results = []

        for max_tokens in test_values:
            print(f"\n{'=' * 60}")
            print(f"TEST: max_tokens = {max_tokens}")
            print(f"{'=' * 60}")
            print(f"\n1. Open config.yaml")
            print(f"2. Find 'llm_max_tokens' under 'model'")
            print(f"3. Change it to: {max_tokens}")
            print(f"4. Save the file")

            ready = input(
                f"\nPress Enter when ready to test max_tokens={max_tokens} (or 's' to skip): "
            ).strip()

            if ready.lower() == "s":
                print(f"Skipping max_tokens={max_tokens}")
                continue

            print(f"\n⏳ Running test with max_tokens={max_tokens}...")

            # Reload config
            self.config = load_config()

            result = run_precise_latency_test(
                "What is this document about?", "config.yaml", self.logger
            )

            if result.get("success"):
                timings = result.get("timings", {})
                quality = result.get("quality", {})

                generation_time = timings.get("generation_time", 0)
                total_time = timings.get("total_time", 0)
                rating = quality.get("rating", "Unknown")
                is_complete = quality.get("is_complete", False)

                print(
                    f"\n[PASS] Result: Gen={generation_time:.1f}s | Total={total_time:.1f}s | Quality={rating}"
                )
                print(
                    f"  Answer Complete: {'Yes' if is_complete else 'No (TRUNCATION WARNING)'}"
                )

                results.append(
                    {
                        "max_tokens": max_tokens,
                        "gen_time": generation_time,
                        "total_time": total_time,
                        "quality": rating,
                        "complete": is_complete,
                    }
                )

                # Log result
                log_tuning_result(
                    "MAX_TOKENS",
                    "max_tokens",
                    max_tokens,
                    timings,
                    rating,
                    f"Complete: {is_complete}",
                    "config.yaml",
                    self.logger,
                )
            else:
                print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown')}")

        # Summary
        if results:
            print("\n" + "=" * 60)
            print("LATENCY TEST SUMMARY")
            print("=" * 60)
            for r in results:
                complete_mark = "[PASS]" if r["complete"] else "[FAIL]"
                print(
                    f"  max_tokens={r['max_tokens']}: Gen={r['gen_time']:.1f}s | Quality={r['quality']} | Complete={complete_mark}"
                )

            # Recommendation
            complete_results = [r for r in results if r["complete"]]
            if complete_results:
                fastest = min(complete_results, key=lambda x: x["gen_time"])
                print(f"\n💡 RECOMMENDATION: Use max_tokens={fastest['max_tokens']}")
                print(f"   (Fastest with complete answers)")
            else:
                print("\n⚠️  WARNING: No tests produced complete answers!")
                print("   Consider increasing max_tokens")

        input("\nPress Enter to continue...")

    def _show_tuning_config(self, console: Any) -> None:
        """Display current tuning configuration."""
        assert self.logger is not None

        from src.analytics import get_tuning_config

        print("\n" + "-" * 60)
        print("CURRENT TUNING CONFIGURATION")
        print("-" * 60)

        config = get_tuning_config("config.yaml", self.logger)

        print(f"\n📊 Text Processing:")
        print(f"   • chunk_size: {config.get('chunk_size', 'Unknown')}")
        print(f"   • chunk_overlap: {config.get('chunk_overlap', 'Unknown')}")

        print(f"\n📊 Model Settings:")
        print(f"   • max_tokens: {config.get('max_tokens', 'Unknown')}")
        print(f"   • temperature: {config.get('temperature', 'Unknown')}")
        print(f"   • device: {config.get('device', 'Unknown')}")

        print(f"\n📊 RAG Settings:")
        print(f"   • retrieval_top_k: {config.get('retrieval_top_k', 'Unknown')}")

        # Show tuning targets if defined
        targets = config.get("tuning_targets", {})
        if targets:
            print(f"\n📊 Tuning Targets:")
            print(
                f"   • retrieval_target: {targets.get('retrieval_target_seconds', 'Not set')}s"
            )
            print(
                f"   • generation_target: {targets.get('generation_target_seconds', 'Not set')}s"
            )

        input("\nPress Enter to continue...")

    def _view_tuning_log(self, console: Any) -> None:
        """View the tuning results log file."""
        results_file = "logs/tuning_results.txt"

        print("\n" + "-" * 60)
        print("TUNING RESULTS LOG")
        print("-" * 60)

        if not os.path.exists(results_file):
            print(f"\n[FAIL] No tuning results found at {results_file}")
            print("Run some tuning tests first!")
            input("\nPress Enter to continue...")
            return

        try:
            with open(results_file, "r", encoding="utf-8") as f:
                content = f.read()

            if content.strip():
                print(f"\n{content}")
            else:
                print("\n(Log file is empty)")
        except Exception as e:
            print(f"\n[FAIL] Error reading log: {e}")

        input("\nPress Enter to continue...")

    def _run_automated_tuning(self, console: Any) -> None:
        """Run the full automated tuning suite."""
        assert self.logger is not None

        print("\n" + "-" * 60)
        print("AUTOMATED TUNING SUITE")
        print("-" * 60)
        print("\nThis will run the automated tuning script.")
        print("It tests multiple configurations and finds the optimal settings.")
        print("\n⚠️  This may take 10-30 minutes on CPU!")

        confirm = input("\nProceed with automated tuning? (y/n): ").strip().lower()

        if confirm != "y":
            print("Cancelled.")
            input("\nPress Enter to continue...")
            return

        # Check if script exists
        script_path = "scripts/run_tuning_test.py"
        if not os.path.exists(script_path):
            print(f"\n[FAIL] Tuning script not found: {script_path}")
            input("\nPress Enter to continue...")
            return

        print("\n⏳ Starting automated tuning...")
        print("=" * 60)

        import subprocess

        try:
            result = subprocess.run(
                [sys.executable, script_path], capture_output=False, text=True
            )

            if result.returncode == 0:
                print("\n[PASS] Automated tuning completed!")
                print("Check logs/tuning_results.txt for detailed results.")
            else:
                print(f"\n[FAIL] Tuning script exited with code {result.returncode}")
        except Exception as e:
            print(f"\n[FAIL] Error running tuning script: {e}")

        input("\nPress Enter to continue...")

    def run_user_audit(self) -> None:
        """Interactive selector to run an audit on a chosen document."""
        assert self.config is not None
        assert self.logger is not None
        from src import audit

        # Use Rich console for nicer formatting if available
        console = Console() if RICH_AVAILABLE else None
        # 1. Connect to ChromaDB and list documents by file_hash
        if not getattr(audit, "CHROMADB_AVAILABLE", False):
            msg = "ChromaDB is not available. Cannot list real documents."
            if console:
                console.print(f"[red]{msg}[/red]")
            else:
                print(msg)
            input("\nPress Enter to continue...")
            return

        if console:
            console.print("Select your Depth Level:")
            console.print("1. Beginner (Basic Overview)")
            console.print("2. Practical Application (How to use it)")
            console.print("3. Advanced (Deep Dive / Hard Questions)")
        else:
            print("Select your Depth Level:")
            print("1. Beginner (Basic Overview)")
            print("2. Practical Application (How to use it)")
            print("3. Advanced (Deep Dive / Hard Questions)")

        role_choice = input("Enter role number: ").strip()
        roles_map = {"1": "beginner", "2": "practical", "3": "advanced"}
        focus_role = roles_map.get(role_choice, "beginner")

        chroma_config = self.config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_directory = chroma_config.get("persist_directory", "data/chroma_db")

        try:
            client = audit.chromadb.PersistentClient(
                path=persist_directory,
                settings=audit.Settings(anonymized_telemetry=False, allow_reset=True),
            )
            collection = client.get_or_create_collection(name=collection_name)

            # Retrieve all entries to extract unique file_hash -> source_file mapping
            results = collection.get(limit=None)
            metadatas = results.get("metadatas", []) if results else []

            file_map = {}
            for meta in metadatas:
                if not isinstance(meta, dict):
                    continue
                fh = meta.get("file_hash")
                sf = meta.get("source_file") or meta.get("source") or None
                if fh and fh not in file_map:
                    file_map[fh] = sf

            if not file_map:
                msg = (
                    "No documents found in ChromaDB collection. Ingest documents first."
                )
                if console:
                    console.print(f"[yellow]{msg}[/yellow]")
                else:
                    print(msg)
                input("\nPress Enter to continue...")
                return

            # Prepare ordered list for display
            docs = list(file_map.items())  # list of (file_hash, source_file)

            # Display options
            if console:
                table = Table(title="Select Document to Audit", show_header=True)
                table.add_column("Index", style="cyan", no_wrap=True, width=6)
                table.add_column("Source File", style="magenta")
                table.add_column("Hash (prefix)", style="green")
                for i, (fh, sf) in enumerate(docs, start=1):
                    display_name = sf if sf else "Unknown"
                    table.add_row(str(i), display_name, fh[:16] + "...")

                console.print(table)
            else:
                print("Select a document to audit:")
                for i, (fh, sf) in enumerate(docs, start=1):
                    print(f"  {i}. {sf or 'Unknown'} ({fh[:16]}...)")

            # 2. Ask User with validation
            while True:
                choice = input("Enter document number (or 'q' to cancel): ").strip()
                if not choice:
                    continue
                if choice.lower() in ("q", "quit", "exit"):
                    print("Cancelled. Returning to main menu...")
                    return
                if not choice.isdigit():
                    print("Invalid input. Please enter a number.")
                    continue

                idx = int(choice) - 1
                if idx < 0 or idx >= len(docs):
                    print(
                        f"Invalid selection. Choose a number between 1 and {len(docs)}"
                    )
                    continue

                chosen_hash, chosen_source = docs[idx]
                break

        except Exception as e:
            err = f"Error accessing ChromaDB: {e}"
            if console:
                console.print(f"[red]{err}[/red]")
            else:
                print(err)
            input("\nPress Enter to continue...")
            return

        # 3. Run Backend Logic
        print("\n[Checking...]")

        try:
            result = audit.verify_document(
                chosen_hash, self.config, self.logger, focus_role=focus_role
            )
        except Exception as e:
            err = f"Error running audit: {e}"
            if console:
                console.print(f"[red]{err}[/red]")
            else:
                print(err)
            input("\nPress Enter to continue...")
            return

        # 4. Show Result (Traffic light)
        score = result.get("score", 0)
        total = result.get("total_questions", 3)

        if console:
            if score == total:
                console.print(
                    Panel(
                        f"[green]Audit Passed! Score: {score}/{total}[/green]",
                        title="Audit Result",
                        border_style="green",
                    )
                )
            elif score == total - 1:
                console.print(
                    Panel(
                        f"[yellow]Warning. Score: {score}/{total}[/yellow]",
                        title="Audit Result",
                        border_style="yellow",
                    )
                )
            else:
                console.print(
                    Panel(
                        f"[red]Critical Error. Score: {score}/{total}[/red]",
                        title="Audit Result",
                        border_style="red",
                    )
                )

            # Show question details
            qtable = Table(title="Questions / Answers", show_header=True)
            qtable.add_column("Question", style="white")
            qtable.add_column("Answer", style="cyan")
            qtable.add_column("Valid", style="green", width=8)

            for q in result.get("questions", []):
                qtable.add_row(
                    q.get("question", ""),
                    q.get("answer", ""),
                    str(q.get("is_valid", False)),
                )

            console.print(qtable)
        else:
            # Fallback text output
            if score == total:
                print(f"\nAudit Passed! Score: {score}/{total}")
            elif score == total - 1:
                print(f"\nWarning. Score: {score}/{total}")
            else:
                print(f"\nCritical Error. Score: {score}/{total}")

            for q in result.get("questions", []):
                print(
                    f"\nQ: {q.get('question', '')}\nA: {q.get('answer', '')}\nValid: {q.get('is_valid', False)}"
                )

        # Return to menu
        input("\nPress Enter to continue...")

    def run(self) -> int:
        """
        Run the main application loop.

        Returns:
            Exit code (0 for success, 1 for error)
        """
        # Display banner
        display_banner()

        # Initialize application
        if not self.initialize():
            print("\n[FAIL] Application initialization failed")
            return 1
        assert self.config is not None
        assert self.logger is not None
        assert self.security_manager is not None

        # Check if authentication is required
        if not self.config.get("security", {}).get("require_authentication", True):
            self.authenticated = True
            self.logger.info("Authentication disabled in config")
        else:
            # Handle first run or authentication
            if self.security_manager.is_first_run():
                if not self.handle_first_run():
                    return 1
                # After first-run setup, user is already authenticated
                self.authenticated = True
                self.logger.info("User authenticated via first-run setup")
            else:
                # Authenticate existing user
                if not self.authenticate_user():
                    return 1

        # Main application loop
        print("\n[PASS] Welcome to ALP!")
        self.logger.info("User session started")

        try:
            while True:
                self.display_main_menu()
                choice = input("Enter your choice: ").strip()

                if not self.handle_menu_choice(choice):
                    break

            print("\n" + "=" * 60)
            print("Thank you for using ALP!")
            print("=" * 60)
            self.logger.info("User session ended normally")
            return 0

        except KeyboardInterrupt:
            print("\n\nSession interrupted by user")
            self.logger.info("User session interrupted (Ctrl+C)")
            return 0
        except Exception as e:
            print(f"\n[FAIL] Unexpected error: {e}")
            self.logger.error(f"Unexpected error in main loop: {e}", exc_info=True)
            return 1


def main():
    """Main entry point."""
    app = ALPApplication()
    exit_code = app.run()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
