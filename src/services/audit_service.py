import logging
import json
from datetime import datetime
from typing import Dict, Any, List

from src.cli import ALPCLI

class AuditService:
    """
    Handles audit and verification logic for ALP.
    Extracted from business_logic.py for better modularity.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger

    def run_audit(self, cli_interface: ALPCLI) -> bool:
        """
        Run consistency audit on a selected document.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if audit was successful, False otherwise
        """
        cli_interface.show_header("🔍 Knowledge Consistency Audit")

        try:
            # Import here to avoid circular dependencies
            from src import audit
            from src.utils import load_ingestion_history

            # Load ingestion history to find documents
            history = load_ingestion_history()
            processed_files = history.get("processed_files", [])

            if not processed_files:
                cli_interface.show_error(
                    "No documents found to audit. Please ingest documents first."
                )
                return False

            # Display available documents
            cli_interface.show_info("\nAvailable documents for audit:")
            for i, doc in enumerate(processed_files, 1):
                name = doc.get("file_name", "Unknown")
                cli_interface.console.print(f"  [cyan]{i}.[/cyan] {name}")

            # Ask user to select a document
            while True:
                selection = cli_interface.input_prompt(
                    "\nSelect document number to audit (or 'q' to quit): "
                )

                if selection.lower() in ["q", "quit", "exit"]:
                    return True

                try:
                    idx = int(selection) - 1
                    if 0 <= idx < len(processed_files):
                        selected_doc = processed_files[idx]
                        break
                    else:
                        cli_interface.show_warning(
                            f"Please enter a number between 1 and {len(processed_files)}"
                        )
                except ValueError:
                    cli_interface.show_warning("Please enter a valid number")

            file_hash = selected_doc.get("file_hash")
            file_name = selected_doc.get("file_name")

            if not file_hash:
                cli_interface.show_error("Selected document is missing hash information")
                return False

            # Select persona/role
            cli_interface.console.print("\n[bold]Select audit perspective:[/bold]")
            cli_interface.console.print("  [cyan]1.[/cyan] Beginner (Focus on clarity)")
            cli_interface.console.print("  [cyan]2.[/cyan] Expert (Focus on accuracy)")
            cli_interface.console.print(
                "  [cyan]3.[/cyan] Skeptic (Focus on claims/evidence)"
            )

            role_choice = cli_interface.input_prompt("\nEnter choice (1-3) [1]: ")
            roles = {"1": "beginner", "2": "expert", "3": "skeptic"}
            focus_role = roles.get(role_choice.strip(), "beginner")

            cli_interface.show_info(
                f"\nStarting audit of '{file_name}' as {focus_role}..."
            )

            with cli_interface.console.status(
                "[bold green]Running comprehensive consistency checks..."
            ):
                result = audit.verify_document(
                    file_hash, self.config, self.logger, focus_role
                )

            if result:
                self._display_audit_results(result, cli_interface)
                return True
            else:
                cli_interface.show_error("Audit failed or returned no results")
                return False

        except Exception as e:
            self.logger.error(f"Audit process failed: {e}")
            cli_interface.show_error(f"Audit process failed: {e}")
            return False

    def _display_audit_results(
        self, result: Dict[str, Any], cli_interface: ALPCLI
    ) -> None:
        """
        Display audit results with traffic light formatting.

        Args:
            result: Audit result dictionary
            cli_interface: CLI interface for display
        """
        from rich.panel import Panel
        from rich.text import Text
        from rich.table import Table

        # Overall Score
        score = result.get("score", 0)
        score_text = Text(f"Overall Score: {score}/3\n", style="bold")

        if score == 3:
            score_text.stylize("green")
            status = "🟢 EXCELLENT"
        elif score == 2:
            score_text.stylize("yellow")
            status = "🟡 GOOD - Minor discrepancies"
        else:
            score_text.stylize("red")
            status = "🔴 POOR - Significant issues detected"

        # Create detailed table
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Category", style="cyan", width=20)
        table.add_column("Assessment", width=60)

        # Basic Checks
        table.add_row(
            "Factual Accuracy",
            result.get("factual_accuracy", "Not assessed").replace("\n", " "),
        )
        table.add_row(
            "Contradictions",
            result.get("contradictions", "Not assessed").replace("\n", " "),
        )
        table.add_row(
            "Confidence", result.get("confidence", "Not assessed").replace("\n", " ")
        )

        # Perspective Analysis (if available)
        perspectives = result.get("perspectives", [])
        if perspectives:
            table.add_section()
            table.add_row(
                "Perspectives Found", f"{len(perspectives)} distinct viewpoints extracted"
            )

            for i, p in enumerate(perspectives, 1):
                viewpoint = p.get("viewpoint", "")
                viewpoint = (
                    viewpoint[:50] + "..." if len(viewpoint) > 50 else viewpoint
                )
                table.add_row(f"Perspective {i}", f"[{p.get('type')}] {viewpoint}")

        # Summary findings
        summary = result.get("summary", "No summary available")

        # Combine into panel
        content = Table.grid(padding=1)
        content.add_row(score_text)
        content.add_row(f"Status: {status}\n")
        content.add_row(table)
        content.add_row("\n[bold]Summary Findings:[/bold]")
        content.add_row(summary)

        panel = Panel(
            content,
            title="📊 Audit Report",
            border_style="blue",
            padding=(1, 2),
        )

        cli_interface.console.print("\n")
        cli_interface.console.print(panel)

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

                audit_result = audit_module.verify_document(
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

            result = self.auto_pilot_ingestion(test_docs)

            cli_interface.display_success("Manual auto-pilot test completed!")
            print(
                f"Audited: {result.get('total_passed', 0)}/{result.get('total_audited', 0)} documents"
            )
            print(f"Average Score: {result.get('avg_score', 0):.2f}/3")

        except Exception as e:
            cli_interface.display_error(f"Manual auto-pilot test failed: {str(e)}")
            self.logger.error(f"Manual auto-pilot test error: {str(e)}")

        cli_interface.prompt_continue()
        return True
