import logging
from typing import Dict, Any, List

from src.ingest import IngestionOrchestrator
from src.cli import ALPCLI

class IngestService:
    """
    Handles document ingestion logic for ALP.
    Extracted from business_logic.py for better modularity.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.orchestrator = IngestionOrchestrator(config, logger)

    def ingest_documents(self, cli_interface: ALPCLI) -> bool:
        """
        Process PDFs from data/new_books directory.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if any documents were processed successfully, False otherwise
        """
        cli_interface.show_header("📚 Document Ingestion")
        self.logger.info("Starting document ingestion process")

        try:
            import os
            import glob
            
            with cli_interface.console.status("[bold green]Initializing orchestrator..."):
                pdf_files = [f for f in glob.glob("data/new_books/*.pdf")]

            if not pdf_files:
                cli_interface.show_warning(
                    "No new PDF documents found in data/new_books/"
                )
                return False

            cli_interface.show_info(f"Found {len(pdf_files)} documents to process")

            # Determine workflow (interactive vs auto)
            results = []
            
            # Use original orchestrator logic directly for batch processing with progress
            import os
            from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=cli_interface.console,
            ) as progress:
                overall_task = progress.add_task(
                    "[bold green]Processing Documents...", total=len(pdf_files)
                )

                for pdf_file in pdf_files:
                    filename = os.path.basename(pdf_file)
                    progress.update(
                        overall_task, description=f"[bold green]Processing [cyan]{filename}"
                    )

                    try:
                        # Pass progress to orchestrator if it supports it, 
                        # otherwise just process and let the orchestrator handle internal progress
                        # Process document
                        self.logger.info(f"Processing document: {pdf_file}")
                        result = self.orchestrator.process_file(pdf_file)

                        # Determine success
                        if result and result.success:
                            results.append({"file": pdf_file, "success": True, "chunks": result.chunks_created})
                        else:
                            results.append({"file": pdf_file, "success": False, "error": result.error_message if result else "Unknown Error"})
                            
                    except Exception as e:
                        self.logger.error(f"Error processing {pdf_file}: {e}")
                        results.append({"file": pdf_file, "success": False, "error": str(e)})

                    progress.advance(overall_task)

            # Summarize results
            successful = sum(1 for r in results if r["success"])
            failed = len(results) - successful
            
            cli_interface.show_success(
                f"Ingestion complete: {successful} succeeded, {failed} failed"
            )
            return successful > 0

        except Exception as e:
            self.logger.error(f"Ingestion process failed: {e}")
            cli_interface.show_error(f"Ingestion failed: {e}")
            return False
