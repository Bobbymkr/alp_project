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
from src.analytics import run_latency_test
from src.chat import create_chat_engine
from src.cli import ALPCLI
from src.ingest import IngestionOrchestrator
from src.security import SecurityManager
from src.utils import calculate_file_hash
from src.services.ingest_service import IngestService
from src.services.chat_service import ChatService
from src.services.audit_service import AuditService
from src.services.backup_service import BackupService
from src.services.domain_service import DomainService
import time


class ALPBusinessLogic:
    """
    Core business logic for ALP application.

    Handles all the main operations without any CLI dependencies.
    This separation allows for easier testing and maintainability.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger) -> None:
        """Initialize business logic with configuration and logger."""
        self.config = config
        self.logger = logger
        self.console = Console() if RICH_AVAILABLE else None
        
        # Initialize services
        self.ingest_service = IngestService(config, logger)
        self.chat_service = ChatService(config, logger)
        self.audit_service = AuditService(config, logger)
        self.backup_service = BackupService(config, logger)
        self.domain_service = DomainService(config, logger)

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
        return self.ingest_service.ingest_documents(cli_interface)

    def chat_with_knowledge_base(self, cli_interface: ALPCLI) -> bool:
        return self.chat_service.chat_with_knowledge_base(cli_interface)

    def run_audit(self, cli_interface: ALPCLI) -> bool:
        return self.audit_service.run_audit(cli_interface)

    def create_backup(self, cli_interface: ALPCLI, security_manager: SecurityManager) -> bool:
        return self.backup_service.create_backup(cli_interface, security_manager)
        
    def manage_domains(self, cli_interface: ALPCLI) -> bool:
        return self.domain_service.manage_domains(cli_interface)

    def view_conflicts(self, cli_interface: ALPCLI) -> bool:
        return self.domain_service.view_conflicts(cli_interface)

    def perspective_chat(self, cli_interface: ALPCLI) -> bool:
        return self.chat_service.perspective_chat(cli_interface)
        
    def manual_auto_pilot_test(self, cli_interface: ALPCLI) -> bool:
        return self.audit_service.manual_auto_pilot_test(cli_interface)

    # -------------------------------------------------------------------------
    # System Dashboard (Kept in Facade because it coordinates various health
    # and latency checks that belong at the orchestrator level)
    # -------------------------------------------------------------------------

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
        if not console:
            cli_interface.display_error("Console is not available.")
            return False

        try:
            # Clear screen for better UX
            console.clear()

            # Gather metrics with loading spinner
            with console.status("[bold cyan]Gathering system telemetry...", spinner="dots"):
                # Run health check
                from src.analytics import AnalyticsEngine
                analytics = AnalyticsEngine(logger=self.logger)
                analytics.config = self.config
                health = analytics.get_system_health()
                
                # Handle error cases
                if "error" in health:
                    console.print(
                        f"[red]Error loading system data: {health['error']}[/red]"
                    )
                    cli_interface.prompt_continue()
                    return False

                # Run quick latency test if DB exists and has documents
                latency_data = {"total_time": 0, "retrieval_time": 0, "generation_time": 0}
                if health.get("status") == "Healthy" and health.get("document_count", 0) > 0:
                    try:
                        import time
                        # Quick non-intrusive latency check
                        test_start = time.time()
                        chat_engine = self.chat_service.get_chat_engine() # Get the initialized engine
                        
                        if chat_engine and hasattr(chat_engine, 'vector_store') and chat_engine.vector_store:
                            retrieval_start = time.time()
                            # Perform a dummy search to measure retrieval latency
                            chat_engine.vector_store.search("test query", top_k=1)
                            retrieval_time = time.time() - retrieval_start
                            
                            total_time = time.time() - test_start
                            # Generation isn't actually run to avoid LLM tokens logging,
                            # so we just record retrieval and total time.
                            
                            latency_data = {
                                "total_time": total_time,
                                "retrieval_time": retrieval_time,
                                "generation_time": 0 # Not measured in this quick test
                            }
                        else:
                            self.logger.warning("Chat engine or vector store not available for latency test.")
                    except Exception as e:
                        self.logger.warning(f"Latency check failed during dashboard load: {e}")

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
        table = Table(
            title="🚀 ALP SYSTEM DASHBOARD",
            show_header=True, header_style="bold magenta", border_style="blue",
            title_style="bold cyan", box=None,
        )
        table.add_column("METRIC", style="cyan", no_wrap=True, width=20)
        table.add_column("VALUE", style="green", justify="right", width=25)
        table.add_column("STATUS", style="white", justify="center", width=15)

        self._add_system_rows(table, health, latency_data)

        main_panel = Panel(Align.center(table), title="🎛️ DASHBOARD CONTROL CENTER", border_style="bold white", padding=(1, 2))
        console.print(main_panel)
        console.print() 

        if latency_data.get("total_time", 0) > 0:
            console.print(self._create_performance_panel(latency_data))
        else:
            console.print(self._create_no_data_panel())

    def _add_system_rows(self, table: Table, health: Dict, latency_data: Dict) -> None:
        """Add system information rows to dashboard table."""
        model_name = health.get("model_name", "Unknown")
        model_display = model_name.split("/")[-1] if "/" in model_name else model_name if model_name != "Unknown" else "Not Configured"
        table.add_row("AI Model", model_display, "🟢 ONLINE" if model_name != "Unknown" else "🔴 OFFLINE")

        device = health.get("device", "Unknown")
        table.add_row("Device Mode", device.upper(), "🟢 GPU" if device == "cuda" else "🟡 CPU" if device == "cpu" else "⚪ Unknown")

        db_size = health.get("db_size_mb", 0)
        size_display = f"{db_size / 1024:.2f} GB" if db_size > 1000 else f"{db_size} MB" if db_size > 0 else "0 MB"
        table.add_row("Database Size", size_display, "🟢 HEALTHY" if db_size > 0 and db_size < 5000 else "🟡 LARGE" if db_size >= 5000 else "🟡 EMPTY")

        doc_count = health.get("document_count", 0)
        table.add_row("Loaded Documents", f"{doc_count:,} chunks" if doc_count > 0 else "0 chunks", "🟢 READY" if doc_count > 0 else "🟡 EMPTY")

        collection_count = health.get("collection_count", 0)
        table.add_row("Collections", str(collection_count), "🟢 OK" if collection_count > 0 else "🟡 NONE")

        memory_mb = health.get("system_memory_mb", 0)
        memory_display = f"{memory_mb / 1024:.1f} GB" if memory_mb > 1024 else f"{memory_mb} MB" if memory_mb > 0 else "Unknown"
        table.add_row("System Memory", memory_display, "🟡 NORMAL" if memory_mb > 0 and memory_mb < 8000 else "🔴 HIGH" if memory_mb >= 8000 else "⚪ N/A")

        cpu_usage = health.get("cpu_usage_percent", 0)
        cpu_display = f"{cpu_usage:.1f}%" if cpu_usage > 0 else "Unknown"
        table.add_row("CPU Usage", cpu_display, "🟢 LOW" if cpu_usage > 0 and cpu_usage < 50 else "🟡 MEDIUM" if cpu_usage >= 50 and cpu_usage < 80 else "🔴 HIGH" if cpu_usage >= 80 else "⚪ N/A")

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

        confidence_badge = "⚪"
        if "High" in pilot_confidence:
            confidence_badge = "🟢"
        elif "Medium" in pilot_confidence:
            confidence_badge = "🟡"
        elif "Low" in pilot_confidence:
            confidence_badge = "🟠"

        table.add_row(
            "Auto Pilot",
            f"{pilot_confidence} | Last: {pilot_last_run}",
            f"{confidence_badge} Archives: {pilot_archive_count}",
        )
        
        status_badges = { "Healthy": "🟢 SYSTEM HEALTHY", "Empty": "🟡 SYSTEM EMPTY", "Misconfigured": "🟠 MISCONFIGURED", "Critical": "🔴 CRITICAL", "Unknown": "⚪ STATUS UNKNOWN" }
        table.add_row("System Status", datetime.now().strftime("%Y-%m-%d %H:%M"), status_badges.get(health.get("status", "Unknown"), "⚪ UNKNOWN"))

    def _create_performance_panel(self, latency_data: Dict) -> Panel:
        """Create performance insights panel."""
        total_time = latency_data.get("total_time", 0)
        retrieval_time = latency_data.get("retrieval_time", 0)
        generation_time = latency_data.get("generation_time", 0)

        perf_text = Text()
        perf_text.append("PERFORMANCE ANALYSIS\n", style="bold cyan")
        if total_time > 0:
            perf_text.append(f"• Retrieval accounts for {retrieval_time / total_time * 100:.1f}% of total time\n", style="green")
            perf_text.append(f"• Generation accounts for {generation_time / total_time * 100:.1f}% of total time\n", style="yellow")

        if total_time > 30:
            perf_text.append("• ⚠️  Total latency is HIGH (>30s)\n• 💡 Consider GPU acceleration\n", style="red")
        elif total_time > 10:
            perf_text.append("• ⚡ Latency is ACCEPTABLE (10-30s)\n", style="yellow")
        else:
            perf_text.append("• 🚀 Latency is EXCELLENT (<10s)\n", style="green")

        return Panel(perf_text, title="📊 PERFORMANCE INSIGHTS", border_style="cyan", padding=(1, 2))

    def _create_no_data_panel(self) -> Panel:
        """Create panel for when no performance data is available."""
        return Panel(
            Text("No performance data available.\nIngest documents and run a chat query to see metrics.", style="yellow"),
            title="📊 PERFORMANCE INSIGHTS", border_style="yellow", padding=(1, 2)
        )
