"""
Domain Registry Module

Manages knowledge domains for active learning:
- Domain configuration storage (YAML-based)
- Source approval workflow
- Progress tracking
- Domain statistics

Domain configs are stored in data/domains/{domain_id}.yaml
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from src.perspective.models import (
    DomainConfig,
    DomainSource,
    DomainStatus,
    SourceStatus,
)


class DomainRegistry:
    """
    Manages knowledge domains for active learning.

    Domains are stored as YAML files for human readability and
    version control compatibility.

    Usage:
        registry = DomainRegistry(config, logger)

        # Create new domain
        domain = registry.create_domain("finance", "Finance & Investing")

        # Add sources for approval
        registry.add_source("finance", source)

        # Approve sources
        registry.approve_source("finance", "src_001", "user_001")

        # Get domain status
        status = registry.get_domain_status("finance")
    """

    def __init__(
        self,
        config: Dict[str, Any],
        logger: logging.Logger,
    ):
        """
        Initialize domain registry.

        Args:
            config: Configuration dictionary
            logger: Logger instance
        """
        self.config = config
        self.logger = logger

        perspective_config = config.get("perspectives", {})
        domain_config = perspective_config.get("domains", {})

        self.domains_dir = Path(domain_config.get("domains_dir", "data/domains"))
        self.auto_fetch_enabled = domain_config.get("auto_fetch_enabled", True)
        self.approval_required = domain_config.get("approval_required", True)

        self.domains_dir.mkdir(parents=True, exist_ok=True)

        self._cache: Dict[str, DomainConfig] = {}

        self.logger.info(
            f"DomainRegistry initialized with domains_dir: {self.domains_dir}"
        )

    def create_domain(
        self,
        domain_id: str,
        name: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        dependencies: Optional[List[str]] = None,
    ) -> DomainConfig:
        """
        Create a new domain.

        Args:
            domain_id: Unique identifier (lowercase, no spaces)
            name: Human-readable name
            description: Domain description
            tags: Optional tags for categorization
            dependencies: Related domain IDs

        Returns:
            Created DomainConfig
        """
        normalized_id = domain_id.lower().replace(" ", "_").replace("-", "_")

        existing = self._load_domain(normalized_id)
        if existing:
            self.logger.warning(f"Domain '{normalized_id}' already exists")
            return existing

        domain = DomainConfig.create_new(normalized_id, name, description)

        if tags:
            domain.tags = tags
        if dependencies:
            domain.dependencies = dependencies

        self._save_domain(domain)
        self._cache[normalized_id] = domain

        self.logger.info(f"Created domain: {normalized_id}")

        return domain

    def get_domain(self, domain_id: str) -> Optional[DomainConfig]:
        """
        Get domain configuration.

        Args:
            domain_id: Domain identifier

        Returns:
            DomainConfig or None if not found
        """
        normalized_id = domain_id.lower().replace(" ", "_")

        if normalized_id in self._cache:
            return self._cache[normalized_id]

        domain = self._load_domain(normalized_id)
        if domain:
            self._cache[normalized_id] = domain

        return domain

    def get_domain_status(self, domain_id: str) -> Dict[str, Any]:
        """
        Get domain status summary.

        Args:
            domain_id: Domain identifier

        Returns:
            Status dictionary
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return {"error": f"Domain '{domain_id}' not found"}

        pending_sources = [
            s for s in domain.sources if s.status == SourceStatus.PENDING_APPROVAL.value
        ]

        approved_sources = [
            s for s in domain.sources if s.status == SourceStatus.APPROVED.value
        ]

        ingested_sources = [
            s for s in domain.sources if s.status == SourceStatus.INGESTED.value
        ]

        return {
            "domain_id": domain.domain_id,
            "name": domain.name,
            "status": domain.status,
            "total_chunks": domain.total_chunks,
            "perspectives": domain.perspectives_count,
            "conflict_clusters": domain.conflict_clusters,
            "sources": {
                "total": len(domain.sources),
                "pending": len(pending_sources),
                "approved": len(approved_sources),
                "ingested": len(ingested_sources),
            },
            "created_at": domain.created_at,
            "updated_at": domain.updated_at,
        }

    def list_domains(
        self,
        status: Optional[str] = None,
    ) -> List[DomainConfig]:
        """
        List all domains, optionally filtered by status.

        Args:
            status: Optional status filter

        Returns:
            List of DomainConfig objects
        """
        domains = []

        for yaml_file in self.domains_dir.glob("*.yaml"):
            domain_id = yaml_file.stem
            domain = self.get_domain(domain_id)

            if domain:
                if status is None or domain.status == status:
                    domains.append(domain)

        return domains

    def add_source(
        self,
        domain_id: str,
        source: DomainSource,
    ) -> bool:
        """
        Add a source to a domain.

        Args:
            domain_id: Domain identifier
            source: DomainSource to add

        Returns:
            True if successful
        """
        domain = self.get_domain(domain_id)
        if not domain:
            self.logger.error(f"Domain '{domain_id}' not found")
            return False

        existing_ids = {s.source_id for s in domain.sources}
        if source.source_id in existing_ids:
            self.logger.warning(
                f"Source '{source.source_id}' already exists in domain '{domain_id}'"
            )
            return False

        if self.approval_required:
            source.status = SourceStatus.PENDING_APPROVAL.value
        else:
            source.status = SourceStatus.APPROVED.value

        domain.sources.append(source)
        domain.updated_at = datetime.now().isoformat()

        self._save_domain(domain)
        self._cache[domain_id] = domain

        self.logger.info(f"Added source '{source.source_id}' to domain '{domain_id}'")

        return True

    def add_sources(
        self,
        domain_id: str,
        sources: List[DomainSource],
    ) -> int:
        """
        Add multiple sources to a domain.

        Args:
            domain_id: Domain identifier
            sources: List of DomainSource objects

        Returns:
            Number of sources added
        """
        added = 0
        for source in sources:
            if self.add_source(domain_id, source):
                added += 1
        return added

    def approve_source(
        self,
        domain_id: str,
        source_id: str,
        approved_by: str,
    ) -> bool:
        """
        Approve a source for ingestion.

        Args:
            domain_id: Domain identifier
            source_id: Source identifier
            approved_by: User who approved (for audit)

        Returns:
            True if successful
        """
        domain = self.get_domain(domain_id)
        if not domain:
            self.logger.error(f"Domain '{domain_id}' not found")
            return False

        for source in domain.sources:
            if source.source_id == source_id:
                source.status = SourceStatus.APPROVED.value
                source.approved_by = approved_by
                domain.updated_at = datetime.now().isoformat()

                self._save_domain(domain)
                self._cache[domain_id] = domain

                self.logger.info(
                    f"Approved source '{source_id}' in domain '{domain_id}' "
                    f"by '{approved_by}'"
                )

                return True

        self.logger.error(f"Source '{source_id}' not found in domain '{domain_id}'")
        return False

    def reject_source(
        self,
        domain_id: str,
        source_id: str,
        reason: Optional[str] = None,
    ) -> bool:
        """
        Reject a source.

        Args:
            domain_id: Domain identifier
            source_id: Source identifier
            reason: Optional rejection reason

        Returns:
            True if successful
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return False

        for source in domain.sources:
            if source.source_id == source_id:
                source.status = SourceStatus.REJECTED.value
                domain.updated_at = datetime.now().isoformat()

                self._save_domain(domain)
                self._cache[domain_id] = domain

                self.logger.info(
                    f"Rejected source '{source_id}' in domain '{domain_id}'"
                    f"{f': {reason}' if reason else ''}"
                )

                return True

        return False

    def mark_source_ingested(
        self,
        domain_id: str,
        source_id: str,
        chunks_created: int,
        perspective_breakdown: Optional[Dict[str, int]] = None,
    ) -> bool:
        """
        Mark a source as ingested.

        Args:
            domain_id: Domain identifier
            source_id: Source identifier
            chunks_created: Number of chunks created
            perspective_breakdown: Count by perspective type

        Returns:
            True if successful
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return False

        for source in domain.sources:
            if source.source_id == source_id:
                source.status = SourceStatus.INGESTED.value
                source.chunks_created = chunks_created
                if perspective_breakdown:
                    source.perspective_breakdown = perspective_breakdown

                domain.total_chunks += chunks_created

                if perspective_breakdown:
                    for perspective, count in perspective_breakdown.items():
                        domain.perspectives_count[perspective] = (
                            domain.perspectives_count.get(perspective, 0) + count
                        )

                domain.updated_at = datetime.now().isoformat()

                self._save_domain(domain)
                self._cache[domain_id] = domain

                return True

        return False

    def update_domain_status(
        self,
        domain_id: str,
        status: str,
    ) -> bool:
        """
        Update domain status.

        Args:
            domain_id: Domain identifier
            status: New status

        Returns:
            True if successful
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return False

        domain.status = status
        domain.updated_at = datetime.now().isoformat()

        if status == DomainStatus.ACTIVE.value:
            domain.learned_at = datetime.now().isoformat()

        self._save_domain(domain)
        self._cache[domain_id] = domain

        self.logger.info(f"Updated domain '{domain_id}' status to '{status}'")

        return True

    def get_pending_sources(
        self,
        domain_id: str,
    ) -> List[DomainSource]:
        """
        Get sources pending approval.

        Args:
            domain_id: Domain identifier

        Returns:
            List of pending DomainSource objects
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return []

        return [
            s for s in domain.sources if s.status == SourceStatus.PENDING_APPROVAL.value
        ]

    def get_approved_sources(
        self,
        domain_id: str,
    ) -> List[DomainSource]:
        """
        Get approved sources ready for ingestion.

        Args:
            domain_id: Domain identifier

        Returns:
            List of approved DomainSource objects
        """
        domain = self.get_domain(domain_id)
        if not domain:
            return []

        return [s for s in domain.sources if s.status == SourceStatus.APPROVED.value]

    def delete_domain(self, domain_id: str) -> bool:
        """
        Delete a domain configuration.

        Args:
            domain_id: Domain identifier

        Returns:
            True if successful
        """
        domain_file = self.domains_dir / f"{domain_id}.yaml"

        if not domain_file.exists():
            self.logger.warning(f"Domain file not found: {domain_file}")
            return False

        try:
            domain_file.unlink()

            if domain_id in self._cache:
                del self._cache[domain_id]

            self.logger.info(f"Deleted domain: {domain_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to delete domain '{domain_id}': {e}")
            return False

    def _load_domain(self, domain_id: str) -> Optional[DomainConfig]:
        """Load domain from YAML file."""
        domain_file = self.domains_dir / f"{domain_id}.yaml"

        if not domain_file.exists():
            return None

        try:
            with open(domain_file, "r") as f:
                data = yaml.safe_load(f)

            return DomainConfig.from_dict(data)

        except Exception as e:
            self.logger.error(f"Failed to load domain '{domain_id}': {e}")
            return None

    def _save_domain(self, domain: DomainConfig) -> bool:
        """Save domain to YAML file."""
        domain_file = self.domains_dir / f"{domain.domain_id}.yaml"

        try:
            with open(domain_file, "w") as f:
                yaml.dump(
                    domain.to_dict(),
                    f,
                    default_flow_style=False,
                    sort_keys=False,
                )
            return True

        except Exception as e:
            self.logger.error(f"Failed to save domain '{domain.domain_id}': {e}")
            return False


def create_domain_registry(
    config: Dict[str, Any],
    logger: logging.Logger,
) -> DomainRegistry:
    """
    Factory function to create DomainRegistry.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        DomainRegistry instance
    """
    return DomainRegistry(config, logger)
