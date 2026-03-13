import logging
import json
import os
from typing import Dict, Any, List, Optional

from src.cli import ALPCLI

class DomainService:
    """
    Handles domain and conflict management logic for ALP.
    Extracted from business_logic.py for better modularity.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger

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
            cli_interface.show_error("Domain management module not available.")
            cli_interface.show_info("Ensure perspective module is installed.")
            cli_interface.prompt_continue()
            return False

        registry = DomainRegistry(self.config, self.logger)

        while True:
            # Reusing existing CLI method for displaying the menu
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
                        cli_interface.show_success(
                            f"Domain '{domain.name}' created with status: {domain.status}"
                        )
                    except Exception as e:
                        cli_interface.show_error(f"Failed to create domain: {e}")
                cli_interface.prompt_continue()
            elif choice == "3":
                domain_id = cli_interface.input_prompt("Enter Domain ID: ")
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
                        cli_interface.show_error(f"Domain '{domain_id}' not found.")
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
                            cli_interface.show_success(
                                f"Source '{source.title}' added to domain."
                            )
                        else:
                            cli_interface.show_error(
                                f"Domain '{source_data['domain_id']}' not found."
                            )
                    except Exception as e:
                        cli_interface.show_error(f"Failed to add source: {e}")
                cli_interface.prompt_continue()
            elif choice == "5":
                domain_id = cli_interface.input_prompt("Enter Domain ID: ")
                if domain_id:
                    domain = registry.get_domain(domain_id)
                    if domain:
                        pending = [
                            s for s in domain.sources if s.status == "pending_approval"
                        ]
                        if pending:
                            cli_interface.console.print(f"\n[cyan]Pending sources for '{domain.name}':[/cyan]")
                            for i, source in enumerate(pending, 1):
                                cli_interface.console.print(f"  {i}. {source.title} ({source.source_type})")

                            source_idx = cli_interface.input_prompt(
                                "\nEnter source number to approve (or 'q' to cancel): "
                            )
                            if source_idx.isdigit():
                                idx = int(source_idx) - 1
                                if 0 <= idx < len(pending):
                                    approved = registry.approve_source(
                                        domain_id,
                                        pending[idx].source_id,
                                        "cli_user",
                                    )
                                    if approved:
                                        cli_interface.show_success(
                                            f"Source '{pending[idx].title}' approved."
                                        )
                                    else:
                                        cli_interface.show_error(
                                            "Failed to approve source."
                                        )
                        else:
                            cli_interface.show_info("No pending sources to approve.")
                    else:
                        cli_interface.show_error(f"Domain '{domain_id}' not found.")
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
                conflict_id = cli_interface.input_prompt("Enter Conflict ID: ")
                if conflict_id:
                    conflict = self._load_conflict(conflict_id)
                    if conflict:
                        cli_interface.display_conflict_detail(conflict)
                    else:
                        cli_interface.show_error(
                            f"Conflict '{conflict_id}' not found."
                        )
                cli_interface.prompt_continue()
            elif choice == "3":
                domain = cli_interface.input_prompt("Enter Domain: ")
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
