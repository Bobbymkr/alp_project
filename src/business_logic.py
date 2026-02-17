"""
Business Logic Module for ALP
Version: 1.1 (Week 11 - Multi-Perspective Integration)
Description: Core business operations separated from CLI interface
Handles document ingestion, chat, audits, performance tuning, and multi-perspective features
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

# Rich imports for dashboard
try:
    from rich.align import Align
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

# Import ALP modules
from src import audit
from src.analytics import (
    get_system_health,
    run_latency_test,
)
from src.chat import create_chat_engine
from src.cli import ALPCLI
from src.ingest import IngestionOrchestrator
from src.security import SecurityManager
from src.utils import calculate_file_hash


class ALPBusinessLogic:
    """
    Core business logic for ALP application.

    Handles all the main operations without any CLI dependencies.
    This separation allows for easier testing and maintainability.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize business logic with configuration and logger."""
        self.config = config
        self.logger = logger
        self.console = Console() if RICH_AVAILABLE else None

    def ingest_documents(self, cli_interface: ALPCLI) -> bool:
        """
        Process PDFs from data/new_books directory.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if any documents were processed successfully, False otherwise
        """
        new_books_dir = self.config.get("paths", {}).get(
            "new_books_dir", "data/new_books"
        )

        # Check for PDFs
        from src.utils import count_files_in_directory

        pdf_count = count_files_in_directory(new_books_dir)

        if pdf_count == 0:
            cli_interface.display_error(f"No PDF files found in {new_books_dir}")
            cli_interface.display_info(
                "Please add PDF files to the directory and try again."
            )
            return False

        cli_interface.display_info(f"Found {pdf_count} PDF file(s) to process")
        cli_interface.display_info("Starting ingestion pipeline...")
        print("=" * 60)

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
        ingested_docs = []  # Track all processed documents for auto-pilot

        for pdf_path in pdf_files:
            print(f"\n📄 Processing: {os.path.basename(pdf_path)}")
            print("-" * 60)

            try:
                result = orchestrator.process_single_file(pdf_path)

                if result.success:
                    print("[PASS] Success!")
                    print(f"  - Chunks created: {result.chunks_created}")
                    print(f"  - Processing time: {result.processing_time:.2f}s")
                    success_count += 1

                    # Store hash for audit
                    try:
                        file_hash = calculate_file_hash(pdf_path)
                        success_hashes.append((file_hash, os.path.basename(pdf_path)))

                        # Track successful document for auto-pilot
                        ingested_docs.append(
                            {
                                "doc_name": os.path.basename(pdf_path),
                                "file_path": pdf_path,
                                "file_hash": file_hash,
                                "status": "success",
                                "chunks_created": result.chunks_created,
                                "processing_time": result.processing_time,
                            }
                        )
                    except Exception as e:
                        self.logger.warning(
                            f"Could not calculate hash for {pdf_path}: {e}"
                        )
                else:
                    print(f"[FAIL] Failed: {result.error_message}")
                    failure_count += 1

                    # Track failed document for auto-pilot reporting
                    ingested_docs.append(
                        {
                            "doc_name": os.path.basename(pdf_path),
                            "file_path": pdf_path,
                            "status": "failed",
                            "error_message": result.error_message,
                            "chunks_created": 0,
                            "processing_time": result.processing_time,
                        }
                    )

            except Exception as e:
                print(f"[FAIL] Unexpected error: {e}")
                self.logger.error(f"Unexpected error processing {pdf_path}: {e}")
                failure_count += 1

                # Track failed document for auto-pilot reporting
                ingested_docs.append(
                    {
                        "doc_name": os.path.basename(pdf_path),
                        "file_path": pdf_path,
                        "status": "failed",
                        "error_message": str(e),
                        "chunks_created": 0,
                        "processing_time": 0.0,
                    }
                )

        # Run Auto-Pilot verification (fail-soft - don't crash ingestion)
        if ingested_docs:
            try:
                self.logger.info("[AUTO-PILOT] Triggering automatic verification...")
                pilot_result = self.auto_pilot_ingestion(ingested_docs)
                self.logger.info(
                    f"[AUTO-PILOT] Verification completed - Score: {pilot_result.get('avg_score', 0):.2f}"
                )
            except Exception as e:
                self.logger.warning(
                    f"[AUTO-PILOT] Auto-pilot verification failed, but ingestion continues: {str(e)}"
                )

        # Display summary
        cli_interface.display_ingestion_summary(
            success_count, failure_count, pdf_count, success_hashes
        )
        cli_interface.prompt_continue()

        return success_count > 0

    def chat_with_knowledge_base(self, cli_interface: ALPCLI) -> bool:
        """
        Interactive chat with the knowledge base using RAG.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if chat was successful, False otherwise
        """
        # Check if database exists
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            cli_interface.display_error("No knowledge base found!")
            cli_interface.display_info(
                "Please ingest documents first (Option 1: Ingest New Books)"
            )
            cli_interface.prompt_continue()
            return False

        cli_interface.display_info("Initializing chat engine...")
        cli_interface.display_info(
            "This may take a few minutes on first run (downloading model)..."
        )
        print()

        # Create chat engine
        chat_engine = create_chat_engine(self.config, self.logger)

        if not chat_engine:
            cli_interface.display_error("Failed to initialize chat engine")
            cli_interface.display_info("Check logs for details")
            cli_interface.prompt_continue()
            return False

        # Display welcome message
        cli_interface.display_chat_welcome()

        # Interactive chat loop
        while True:
            try:
                # Get user question
                question = cli_interface.get_chat_input()

                # Handle commands
                if not question:
                    continue

                if question.lower() in ["exit", "quit", "q"]:
                    cli_interface.display_success("Returning to main menu...")
                    break

                if question.lower() == "help":
                    cli_interface.display_chat_help()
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
        cli_interface.prompt_continue()
        return True

    def run_audit(self, cli_interface: ALPCLI) -> bool:
        """
        Run consistency audit on a selected document.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if audit was successful, False otherwise
        """
        # Check if ChromaDB is available
        if not getattr(audit, "CHROMADB_AVAILABLE", False):
            msg = "ChromaDB is not available. Cannot list real documents."
            if cli_interface.console:
                cli_interface.console.print(f"[red]{msg}[/red]")
            else:
                print(msg)
            cli_interface.prompt_continue()
            return False

        # Get user role selection
        focus_role = cli_interface.select_audit_role()

        # Connect to ChromaDB and list documents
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
                if cli_interface.console:
                    cli_interface.console.print(f"[yellow]{msg}[/yellow]")
                else:
                    print(msg)
                cli_interface.prompt_continue()
                return False

            # Prepare ordered list for display
            docs = list(file_map.items())  # list of (file_hash, source_file)

            # Let user select document
            chosen_hash, chosen_source = cli_interface.select_document_from_list(docs)

            if chosen_hash is None:
                print("Cancelled. Returning to main menu...")
                return False

        except Exception as e:
            err = f"Error accessing ChromaDB: {e}"
            if cli_interface.console:
                cli_interface.console.print(f"[red]{err}[/red]")
            else:
                print(err)
            cli_interface.prompt_continue()
            return False

        # Run audit
        print("\n[Checking...]")

        try:
            result = audit.verify_document(
                chosen_hash, self.config, self.logger, focus_role=focus_role
            )
        except Exception as e:
            err = f"Error running audit: {e}"
            if cli_interface.console:
                cli_interface.console.print(f"[red]{err}[/red]")
            else:
                print(err)
            cli_interface.prompt_continue()
            return False

        # Display results
        self._display_audit_results(result, cli_interface)
        cli_interface.prompt_continue()
        return True

    def _display_audit_results(self, result: Dict[str, Any], cli_interface) -> None:
        """
        Display audit results with traffic light formatting.

        Args:
            result: Audit result dictionary
            cli_interface: CLI interface for display
        """
        score = result.get("score", 0)
        total = result.get("total_questions", 3)

        if cli_interface.console:
            if score == total:
                cli_interface.console.print(
                    Panel(
                        f"[green]Audit Passed! Score: {score}/{total}[/green]",
                        title="Audit Result",
                        border_style="green",
                    )
                )
            elif score == total - 1:
                cli_interface.console.print(
                    Panel(
                        f"[yellow]Warning. Score: {score}/{total}[/yellow]",
                        title="Audit Result",
                        border_style="yellow",
                    )
                )
            else:
                cli_interface.console.print(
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

            cli_interface.console.print(qtable)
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
        cli_interface.display_info("Creating Backup...")

        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            cli_interface.display_error("No database found to backup")
            return False

        backup_path = security_manager.create_backup(chroma_db_dir, "chroma_db_backup")

        if backup_path:
            cli_interface.display_success(f"Backup created successfully: {backup_path}")

            # Cleanup old backups
            max_backups = self.config.get("backup", {}).get("max_backup_count", 5)
            security_manager.cleanup_old_backups(max_backups)
            return True
        else:
            cli_interface.display_error("Backup failed")
            return False

    def show_dashboard(self, cli_interface: ALPCLI) -> bool:
        """
        Display the Master Dashboard with UI/UX best practices using Rich.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if dashboard was displayed successfully, False otherwise
        """
        if not RICH_AVAILABLE:
            cli_interface.display_error(
                "Rich library not available. Cannot display dashboard."
            )
            cli_interface.display_info("Please install Rich: pip install rich")
            return False

        console = cli_interface.console

        try:
            # Clear screen for better UX
            console.clear()

            # Load System Health Data
            health = get_system_health("config.yaml", self.logger)

            # Handle error cases
            if "error" in health:
                console.print(
                    f"[red]Error loading system data: {health['error']}[/red]"
                )
                cli_interface.prompt_continue()
                return False

            # Run Performance Tests (if documents exist)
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

            # Create and display dashboard
            self._create_dashboard_display(health, latency_data, console)

            # Add Footer with Instructions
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

        cli_interface.prompt_continue()
        return True

    def _create_dashboard_display(
        self, health: Dict, latency_data: Dict, console: Console
    ) -> None:
        """Create the dashboard display with system metrics."""
        # Create the Main Dashboard Table
        table = Table(
            title="🚀 ALP SYSTEM DASHBOARD",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
            title_style="bold cyan",
            box=None,
        )

        # Define Table Structure
        table.add_column("METRIC", style="cyan", no_wrap=True, width=20)
        table.add_column("VALUE", style="green", justify="right", width=25)
        table.add_column("STATUS", style="white", justify="center", width=15)

        # Add system information rows
        self._add_system_rows(table, health, latency_data)

        # Wrap table in panel
        main_panel = Panel(
            Align.center(table),
            title="🎛️ DASHBOARD CONTROL CENTER",
            border_style="bold white",
            padding=(1, 2),
        )

        console.print(main_panel)
        console.print()  # Add spacing

        # Add performance insights panel
        if latency_data.get("total_time", 0) > 0:
            performance_panel = self._create_performance_panel(latency_data)
        else:
            performance_panel = self._create_no_data_panel()

        console.print(performance_panel)

    def _add_system_rows(self, table: Table, health: Dict, latency_data: Dict) -> None:
        """Add system information rows to dashboard table."""
        # AI Model Status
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

        # Device Mode
        device = health.get("device", "Unknown")
        device_status = (
            "🟢 GPU"
            if device == "cuda"
            else "🟡 CPU"
            if device == "cpu"
            else "⚪ Unknown"
        )
        table.add_row("Device Mode", device.upper(), device_status)

        # Database Size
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

        # Document Count
        doc_count = health.get("document_count", 0)
        if doc_count > 0:
            doc_display = f"{doc_count:,} chunks"
            doc_status = "🟢 READY"
        else:
            doc_display = "0 chunks"
            doc_status = "🟡 EMPTY"
        table.add_row("Loaded Documents", doc_display, doc_status)

        # Collection Count
        collection_count = health.get("collection_count", 0)
        table.add_row(
            "Collections",
            str(collection_count),
            "🟢 OK" if collection_count > 0 else "🟡 NONE",
        )

        # System Memory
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

        # CPU Usage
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

        # Performance metrics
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

        # Auto-Pilot Status
        pilot_confidence = health.get("pilot_confidence", "Not Run Yet")
        pilot_last_run = health.get("pilot_last_run", "Never")
        pilot_archive_count = health.get("pilot_archive_count", 0)

        confidence_badges = {
            "High Confidence": "🟢",
            "Medium Confidence": "🟡",
            "Low Confidence": "🟠",
            "Not Run Yet": "⚪",
        }
        confidence_badge = confidence_badges.get(
            pilot_confidence.split(" ")[0] + " Confidence", "⚪"
        )

        table.add_row(
            "Auto Pilot",
            f"{pilot_confidence} | Last: {pilot_last_run}",
            f"{confidence_badge} Archives: {pilot_archive_count}",
        )

        # Overall Status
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

    def _create_performance_panel(self, latency_data: Dict) -> Panel:
        """Create performance insights panel."""
        total_time = latency_data.get("total_time", 0)
        retrieval_time = latency_data.get("retrieval_time", 0)
        generation_time = latency_data.get("generation_time", 0)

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
            performance_text.append("• ⚠️  Total latency is HIGH (>30s)\n", style="red")
            performance_text.append("• 💡 Consider GPU acceleration\n", style="blue")
        elif total_time > 10:
            performance_text.append(
                "• ⚡ Latency is ACCEPTABLE (10-30s)\n", style="yellow"
            )
        else:
            performance_text.append("• 🚀 Latency is EXCELLENT (<10s)\n", style="green")

        return Panel(
            performance_text,
            title="📊 PERFORMANCE INSIGHTS",
            border_style="cyan",
            padding=(1, 2),
        )

    def _create_no_data_panel(self) -> Panel:
        """Create panel for when no performance data is available."""
        no_data_text = Text(
            "No performance data available.\nIngest documents and run a chat query to see performance metrics.",
            style="yellow",
        )
        return Panel(
            no_data_text,
            title="📊 PERFORMANCE INSIGHTS",
            border_style="yellow",
            padding=(1, 2),
        )

    def auto_pilot_ingestion(
        self, ingested_docs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        The Auto-Pilot. It verifies understanding of new data immediately after ingestion.

        This function runs automatically after document ingestion to audit the system's
        grasp of newly added knowledge. It handles partial successes, tracks failures,
        and provides comprehensive reporting.

        Args:
            ingested_docs: List of documents that were processed during ingestion.
                          Each dict should contain 'doc_name', 'status', and other metadata.

        Returns:
            Dictionary with audit results and metrics for dashboard display.
        """
        from src import audit
        from src import audit as audit_module

        logger = self.logger
        audit_module.write_log(
            "Starting verification of newly ingested documents", "info"
        )
        logger.info("[AUTO-PILOT] Starting verification of newly ingested documents...")

        # Separate successes and failures
        successful_docs = []
        failed_docs = []

        for doc in ingested_docs:
            if doc.get("status") == "success":
                successful_docs.append(doc)
            else:
                failed_docs.append(doc)

        total_audited = len(ingested_docs)
        total_passed = len(successful_docs)
        total_failed = len(failed_docs)

        processing_msg = f"Processing {total_audited} documents: {total_passed} successful, {total_failed} failed"
        audit_module.write_log(processing_msg, "info")
        logger.info(f"[AUTO-PILOT] {processing_msg}")

        # Audit successful documents only
        successful_scores = []

        for doc in successful_docs:
            try:
                doc_name = doc.get("doc_name", "unknown")
                audit_module.write_log(f"Auditing document: {doc_name}", "debug")
                logger.debug(f"[AUTO-PILOT] Auditing document: {doc_name}")

                # Run audit using existing audit.verify_document function
                # We need to get file_hash from the document metadata
                file_hash = doc.get("file_hash")
                if not file_hash:
                    audit_module.write_log(
                        f"No file_hash found for {doc_name}, skipping audit", "debug"
                    )
                    logger.warning(
                        f"[AUTO-PILOT] No file_hash found for {doc_name}, skipping audit"
                    )
                    continue

                audit_result = audit.verify_document(
                    file_hash, self.config, logger, focus_role="beginner"
                )

                if audit_result and audit_result.get("score", 0) > 0:
                    score = audit_result.get("score", 0)
                    successful_scores.append(score)
                    audit_module.write_log(f"Score: {score}/3 for {doc_name}", "audit")
                    logger.info(f"[AUTO-PILOT] PASS: {doc_name} (Score: {score}/3)")
                else:
                    audit_module.write_log(f"Audit failed for {doc_name}", "debug")
                    logger.warning(f"[AUTO-PILOT] Audit failed for {doc_name}")

            except Exception as e:
                audit_module.write_log(
                    f"Error auditing {doc.get('doc_name', 'unknown')}: {str(e)}",
                    "debug",
                )
                logger.warning(
                    f"[AUTO-PILOT] Error auditing {doc.get('doc_name', 'unknown')}: {str(e)}"
                )
                continue

        # Calculate average score (prevent zero division)
        avg_score = (
            sum(successful_scores) / len(successful_scores)
            if successful_scores
            else 0.0
        )

        # Write status file for dashboard
        status_data = {
            "timestamp": datetime.now().isoformat(),
            "total_audited": total_audited,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "avg_score": avg_score,
        }

        try:
            status_file = "logs/auto_pilot_status.json"
            with open(status_file, "w", encoding="utf-8") as f:
                json.dump(status_data, f, indent=2)
            audit_module.write_log(
                f"Status updated: {len(successful_scores)} audits, avg_score: {avg_score:.2f}",
                "info",
            )
            logger.debug(f"[AUTO-PILOT] Status written to {status_file}")
        except Exception as e:
            audit_module.write_log(f"Failed to write status file: {str(e)}", "debug")
            logger.warning(f"[AUTO-PILOT] Failed to write status file: {str(e)}")

        # Log final summary
        if successful_scores:
            summary_msg = f"Verification complete: {len(successful_scores)}/{total_passed} documents audited, avg_score: {avg_score:.2f}"
            audit_module.write_log(summary_msg, "info")
            logger.info(f"[AUTO-PILOT] {summary_msg}")
        else:
            audit_module.write_log("No successful audits completed", "info")
            logger.info("[AUTO-PILOT] No successful audits completed")

        if failed_docs:
            failed_names = [doc.get("doc_name", "unknown") for doc in failed_docs]
            failed_msg = f"Failed documents: {', '.join(failed_names)}"
            audit_module.write_log(failed_msg, "info")
            logger.info(f"[AUTO-PILOT] {failed_msg}")

        return status_data

    def manual_auto_pilot_test(self, cli_interface: ALPCLI) -> bool:
        """
        Manually trigger auto-pilot verification on recently ingested documents.

        This allows testing the auto-pilot system without running full ingestion.
        It will audit the most recently processed documents.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if test completed, False otherwise
        """
        cli_interface.display_info("Manual Auto-Pilot Test")
        cli_interface.display_info(
            "This will run verification on recently ingested documents."
        )
        print()

        try:
            from src.utils import load_ingestion_history

            history = load_ingestion_history()

            if not history.get("processed_files"):
                cli_interface.display_error(
                    "No ingestion history found. Run ingestion first."
                )
                cli_interface.prompt_continue()
                return False

            recent_successes = []
            for record in history["processed_files"]:
                if record.get("status") == "success":
                    recent_successes.append(
                        {
                            "doc_name": record.get("file_name", "unknown"),
                            "file_path": record.get("file_path", ""),
                            "file_hash": record.get("file_hash", ""),
                            "status": "success",
                        }
                    )

            if not recent_successes:
                cli_interface.display_error(
                    "No successful ingestions found in history."
                )
                cli_interface.prompt_continue()
                return False

            test_docs = recent_successes[-10:]

            cli_interface.display_info(
                f"Found {len(test_docs)} recently ingested documents to test."
            )
            print()

            result = self.auto_pilot_ingestion(test_docs)

            cli_interface.display_success("Manual auto-pilot test completed!")
            print(
                f"Audited: {result.get('total_passed', 0)}/{result.get('total_audited', 0)} documents"
            )
            print(f"Average Score: {result.get('avg_score', 0):.2f}/3")
            print()

        except Exception as e:
            cli_interface.display_error(f"Manual auto-pilot test failed: {str(e)}")
            self.logger.error(f"Manual auto-pilot test error: {str(e)}")

        cli_interface.prompt_continue()
        return True

    def perspective_chat(self, cli_interface: ALPCLI) -> bool:
        """
        Interactive multi-perspective chat with the knowledge base.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if chat was successful, False otherwise
        """
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )

        if not os.path.exists(chroma_db_dir):
            cli_interface.display_error("No knowledge base found!")
            cli_interface.display_info(
                "Please ingest documents first (Option 1: Ingest New Books)"
            )
            cli_interface.prompt_continue()
            return False

        perspectives_enabled = self.config.get("features", {}).get(
            "perspectives_enabled", False
        )
        if not perspectives_enabled:
            cli_interface.display_error("Multi-perspective mode is disabled.")
            cli_interface.display_info("Enable 'perspectives_enabled' in config.yaml")
            cli_interface.prompt_continue()
            return False

        cli_interface.display_info("Initializing multi-perspective chat engine...")
        print()

        chat_engine = create_chat_engine(self.config, self.logger)

        if not chat_engine:
            cli_interface.display_error("Failed to initialize chat engine")
            cli_interface.prompt_continue()
            return False

        if not hasattr(chat_engine, "ask_question_with_perspectives"):
            cli_interface.display_error(
                "Multi-perspective mode not available in chat engine."
            )
            cli_interface.prompt_continue()
            return False

        cli_interface.display_perspective_chat_welcome()

        current_domain = None

        while True:
            try:
                question, domain = cli_interface.get_perspective_chat_input()

                if not question:
                    continue

                if question.lower() in ["exit", "quit", "q"]:
                    cli_interface.display_success("Returning to main menu...")
                    break

                if domain:
                    current_domain = domain

                result = chat_engine.ask_question_with_perspectives(
                    question, domain=current_domain
                )

                cli_interface.display_perspective_response(result)

            except KeyboardInterrupt:
                print("\n\n[PASS] Chat interrupted. Returning to main menu...")
                break
            except Exception as e:
                print(f"\n[FAIL] Error: {e}")
                self.logger.error(f"Error in perspective chat loop: {e}")

        print()
        cli_interface.prompt_continue()
        return True

    def manage_domains(self, cli_interface: ALPCLI) -> bool:
        """
        Domain management interface.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if management was successful, False otherwise
        """
        try:
            from src.perspective import DomainRegistry
        except ImportError:
            cli_interface.display_error("Domain management module not available.")
            cli_interface.display_info("Ensure perspective module is installed.")
            cli_interface.prompt_continue()
            return False

        registry = DomainRegistry(self.config, self.logger)

        while True:
            choice = cli_interface.display_domain_menu()

            if choice == "0":
                break
            elif choice == "1":
                domains = registry.list_domains()
                cli_interface.display_domains_list(
                    [
                        {
                            "domain_id": d.domain_id,
                            "name": d.name,
                            "status": d.status,
                            "total_chunks": d.total_chunks,
                            "sources_count": len(d.sources),
                            "conflict_clusters": d.conflict_clusters,
                        }
                        for d in domains
                    ]
                )
                cli_interface.prompt_continue()
            elif choice == "2":
                domain_data = cli_interface.get_domain_creation_input()
                if domain_data:
                    try:
                        domain = registry.create_domain(
                            domain_id=domain_data["domain_id"],
                            name=domain_data["name"],
                            description=domain_data.get("description", ""),
                        )
                        cli_interface.display_success(
                            f"Domain '{domain.name}' created with status: {domain.status}"
                        )
                    except Exception as e:
                        cli_interface.display_error(f"Failed to create domain: {e}")
                cli_interface.prompt_continue()
            elif choice == "3":
                domain_id = input("Enter Domain ID: ").strip()
                if domain_id:
                    domain = registry.get_domain(domain_id)
                    if domain:
                        cli_interface.display_domain_status(
                            {
                                "domain_id": domain.domain_id,
                                "name": domain.name,
                                "status": domain.status,
                                "total_chunks": domain.total_chunks,
                                "sources_count": len(domain.sources),
                                "perspectives_breakdown": domain.perspectives_count,
                                "conflict_clusters": domain.conflict_clusters,
                            }
                        )
                    else:
                        cli_interface.display_error(f"Domain '{domain_id}' not found.")
                cli_interface.prompt_continue()
            elif choice == "4":
                source_data = cli_interface.get_domain_source_input()
                if source_data:
                    try:
                        from src.perspective.models import DomainSource

                        domain = registry.get_domain(source_data["domain_id"])
                        if domain:
                            source = DomainSource(
                                source_id=f"src_{len(domain.sources) + 1}",
                                source_type=source_data["source_type"],
                                url_or_path=source_data["url_or_path"],
                                title=source_data["title"],
                                author_or_channel=source_data.get(
                                    "author_or_channel", "Unknown"
                                ),
                            )
                            registry.add_source(source_data["domain_id"], source)
                            cli_interface.display_success(
                                f"Source '{source.title}' added to domain."
                            )
                        else:
                            cli_interface.display_error(
                                f"Domain '{source_data['domain_id']}' not found."
                            )
                    except Exception as e:
                        cli_interface.display_error(f"Failed to add source: {e}")
                cli_interface.prompt_continue()
            elif choice == "5":
                domain_id = input("Enter Domain ID: ").strip()
                if domain_id:
                    domain = registry.get_domain(domain_id)
                    if domain:
                        pending = [
                            s for s in domain.sources if s.status == "pending_approval"
                        ]
                        if pending:
                            print(f"\nPending sources for '{domain.name}':")
                            for i, source in enumerate(pending, 1):
                                print(f"  {i}. {source.title} ({source.source_type})")

                            source_idx = input(
                                "\nEnter source number to approve (or 'q' to cancel): "
                            ).strip()
                            if source_idx.isdigit():
                                idx = int(source_idx) - 1
                                if 0 <= idx < len(pending):
                                    approved = registry.approve_source(
                                        domain_id,
                                        pending[idx].source_id,
                                        "cli_user",
                                    )
                                    if approved:
                                        cli_interface.display_success(
                                            f"Source '{pending[idx].title}' approved."
                                        )
                                    else:
                                        cli_interface.display_error(
                                            "Failed to approve source."
                                        )
                        else:
                            cli_interface.display_info("No pending sources to approve.")
                    else:
                        cli_interface.display_error(f"Domain '{domain_id}' not found.")
                cli_interface.prompt_continue()

        return True

    def view_conflicts(self, cli_interface: ALPCLI) -> bool:
        """
        Conflict viewing interface.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if viewing was successful, False otherwise
        """
        while True:
            choice = cli_interface.display_conflicts_menu()

            if choice == "0":
                break
            elif choice == "1":
                conflicts = self._load_conflicts()
                cli_interface.display_conflicts_list(conflicts)
                cli_interface.prompt_continue()
            elif choice == "2":
                conflict_id = input("Enter Conflict ID: ").strip()
                if conflict_id:
                    conflict = self._load_conflict(conflict_id)
                    if conflict:
                        cli_interface.display_conflict_detail(conflict)
                    else:
                        cli_interface.display_error(
                            f"Conflict '{conflict_id}' not found."
                        )
                cli_interface.prompt_continue()
            elif choice == "3":
                domain = input("Enter Domain: ").strip()
                if domain:
                    conflicts = self._load_conflicts(domain=domain)
                    cli_interface.display_conflicts_list(conflicts)
                cli_interface.prompt_continue()

        return True

    def _load_conflicts(self, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        """Load conflicts from cache directory."""
        conflicts = []

        conflict_config = self.config.get("perspectives", {}).get(
            "conflict_detection", {}
        )
        cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")

        if not os.path.exists(cache_dir):
            return conflicts

        for filename in os.listdir(cache_dir):
            if filename.endswith(".json"):
                try:
                    with open(os.path.join(cache_dir, filename)) as f:
                        data = json.load(f)
                        if domain and data.get("domain") != domain:
                            continue
                        conflicts.append(
                            {
                                "cluster_id": filename.replace(".json", ""),
                                "topic": data.get("topic", "Unknown"),
                                "domain": data.get("domain", "general"),
                                "consensus_score": data.get("consensus_score", 0.5),
                            }
                        )
                except Exception:
                    continue

        return conflicts

    def _load_conflict(self, conflict_id: str) -> Optional[Dict[str, Any]]:
        """Load a specific conflict by ID."""
        conflict_config = self.config.get("perspectives", {}).get(
            "conflict_detection", {}
        )
        cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")
        conflict_file = os.path.join(cache_dir, f"{conflict_id}.json")

        if not os.path.exists(conflict_file):
            return None

        try:
            with open(conflict_file) as f:
                return json.load(f)
        except Exception:
            return None
