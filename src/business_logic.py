"""
Business Logic Module for ALP
Version: 1.0
Description: Core business operations separated from CLI interface
Handles document ingestion, chat, audits, and performance tuning
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List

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

    def ingest_course(self, cli_interface: ALPCLI) -> bool:
        """
        Interactive prompt to ingest a structured course (YouTube/Coursera/ZIP).
        """
        print("\n" + "=" * 60)
        print("COURSE INGESTION")
        print("=" * 60)
        print("Supported sources:")
        print("1. YouTube Playlist URL")
        print("2. Coursera Course Slug (e.g., machine-learning)")
        print("3. Local ZIP File")
        
        choice = input("\nSelect source type (1-3): ").strip()
        
        source = ""
        course_name = ""
        cookies_path = None
        source_type = ""
        
        if choice == "1":
            source_type = "youtube"
            source = input("Enter YouTube Playlist URL: ").strip()
            course_name = input("Enter a name for this course: ").strip()
        elif choice == "2":
            source_type = "coursera"
            source = input("Enter Coursera slug (e.g. machine-learning): ").strip()
            course_name = source
            cookies_path = input("Enter path to cookies.txt: ").strip()
        elif choice == "3":
            source_type = "zip"
            source = input("Enter path to local ZIP file: ").strip()
            course_name = input("Enter a name for this course: ").strip()
        else:
            cli_interface.display_error("Invalid choice.")
            return False

        if not source:
            cli_interface.display_error("Source cannot be empty.")
            return False

        cli_interface.display_info(f"Starting course ingestion for '{course_name}'...")
        print("=" * 60)

        import time
        import hashlib
        from src.ingestion.course_loader import CourseLoader
        from src.ingest import TextChunker, ChromaDBManager, EmbeddingGenerator
        from src.retriever.document_tree_builder import DocumentTreeBuilder
        from src.learning.knowledge_graph import KnowledgeGraphProvider
        from src.learning.source_manager import SourceManager

        start_time = time.time()
        course_loader = CourseLoader(self.config)
        blocks = []
        
        try:
            if source_type == "youtube":
                blocks = course_loader.ingest_youtube_playlist(source)
            elif source_type == "coursera":
                blocks = course_loader.ingest_coursera(source, cookies_path)
            elif source_type == "zip":
                blocks = course_loader.ingest_zip(source, course_name)
                
            if not blocks:
                cli_interface.display_error("No valid content extracted from course source.")
                return False

            videos_data = {}
            for block in blocks:
                v_name = block["metadata"].get("video_name", "unknown_video")
                if v_name not in videos_data:
                    videos_data[v_name] = []
                videos_data[v_name].append(block)
                
            text_chunker = TextChunker(self.config, self.logger)
            embedding_generator = EmbeddingGenerator(self.config, self.logger)
            chroma_manager = ChromaDBManager(self.config, self.logger)
            source_manager = SourceManager(self.config, self.logger)
            
            kg_config = self.config.get("knowledge_graph", {})
            if kg_config.get("provider", "networkx") == "neo4j":
                from src.learning.graph_neo4j import GraphNeo4j
                kg_provider = GraphNeo4j(self.config, self.logger)
            else:
                from src.learning.graph_networkx import GraphNetworkX
                kg_provider = GraphNetworkX(self.config, self.logger)
            
            if not kg_provider.is_connected():
                kg_provider.connect()
                
            tree_builder = DocumentTreeBuilder(kg_provider, self.logger)
            stored_chunks = 0
            
            for video_name, video_blocks in videos_data.items():
                # Extract path from first block's metadata
                first_block = video_blocks[0] if video_blocks else {}
                video_path = first_block.get("metadata", {}).get("source", "unknown_source")

                # Track source only if file exists (might be transient in some loaders)
                if os.path.exists(video_path):
                    from src.utils import calculate_file_hash
                    source_manager.track_source(video_path, collection_id=course_name)
                    file_hash = calculate_file_hash(video_path)
                else:
                    file_hash = hashlib.sha256(video_name.encode()).hexdigest()
                
                # Log transient processing
                if not os.path.exists(video_path):
                    self.logger.info(f"Processing transient video context: {video_name}")
                
                video_chunks = []
                for block in video_blocks:
                    chunks = text_chunker.chunk_text(block.get("text", ""), block.get("metadata", {}))
                    video_chunks.extend(chunks)
                    
                for chunk in video_chunks:
                    try:
                        embedding = embedding_generator.generate_embeddings([chunk])
                        if embedding:
                            chroma_manager.add_documents([chunk], embedding, file_hash, chunk.metadata)
                            stored_chunks += 1
                    except Exception as e:
                        self.logger.warning(f"Failed to embed chunk for {video_name}: {e}")
                        
                dict_chunks = [{"text": c.page_content, "metadata": c.metadata} for c in video_chunks]
                tree_builder.build_tree(dict_chunks, source_file=video_name)
                
            if kg_provider.is_connected():
                kg_provider.disconnect()
                
            process_time = time.time() - start_time
            cli_interface.display_success(f"Course Ingestion Complete! {stored_chunks} chunks stored in {process_time:.2f}s")
            
        except Exception as e:
            self.logger.error(f"Course ingestion failed: {e}", exc_info=True)
            cli_interface.display_error(f"Course ingestion failed: {e}")
            return False

        cli_interface.prompt_continue()
        return True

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
