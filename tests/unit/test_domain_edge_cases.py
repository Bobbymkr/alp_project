"""
Unit Tests for Domain Registry Edge Cases

Tests domain management with error handling and edge cases.

Run: pytest tests/unit/test_domain_edge_cases.py -v
"""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.domain import DomainRegistry
from src.perspective.models import (
    DomainConfig,
    DomainSource,
    DomainStatus,
    SourceStatus,
)
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
)


class TestDomainRegistryInit:
    """Tests for DomainRegistry initialization."""

    def test_init_creates_domains_dir(self):
        """Test that initialization creates domains directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()

            registry = DomainRegistry(config, logger)

            assert registry.domains_dir == Path(tmpdir)

    def test_init_custom_settings(self):
        """Test initialization with custom settings."""
        config = create_test_config()
        config["perspectives"]["domains"]["auto_fetch_enabled"] = False
        config["perspectives"]["domains"]["approval_required"] = False
        logger = create_test_logger()

        registry = DomainRegistry(config, logger)

        assert registry.auto_fetch_enabled is False
        assert registry.approval_required is False


class TestDomainRegistryCreate:
    """Tests for domain creation."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_create_domain_basic(self, registry):
        """Test creating a basic domain."""
        domain = registry.create_domain("finance", "Finance & Investing")

        assert domain.domain_id == "finance"
        assert domain.name == "Finance & Investing"
        assert domain.status == DomainStatus.REQUESTED.value

    def test_create_domain_with_description(self, registry):
        """Test creating domain with description."""
        domain = registry.create_domain(
            "health", "Health & Wellness", description="Health-related content"
        )

        assert domain.description == "Health-related content"

    def test_create_domain_with_tags(self, registry):
        """Test creating domain with tags."""
        domain = registry.create_domain(
            "tech", "Technology", tags=["ai", "software", "hardware"]
        )

        assert "ai" in domain.tags
        assert "software" in domain.tags

    def test_create_domain_with_dependencies(self, registry):
        """Test creating domain with dependencies."""
        registry.create_domain("base", "Base Domain")
        domain = registry.create_domain(
            "advanced", "Advanced Domain", dependencies=["base"]
        )

        assert "base" in domain.dependencies

    def test_create_domain_normalizes_id(self, registry):
        """Test that domain ID is normalized."""
        domain = registry.create_domain("Finance Investing", "Finance")

        assert domain.domain_id == "finance_investing"

    def test_create_domain_already_exists(self, registry):
        """Test creating domain that already exists returns existing."""
        domain1 = registry.create_domain("test", "Test Domain")
        domain2 = registry.create_domain("test", "Another Domain")

        assert domain1.domain_id == domain2.domain_id
        assert domain2.name == "Test Domain"

    def test_create_domain_with_hyphens(self, registry):
        """Test domain ID with hyphens is normalized."""
        domain = registry.create_domain("my-test-domain", "Test")

        assert domain.domain_id == "my_test_domain"


class TestDomainRegistryGet:
    """Tests for domain retrieval."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_get_domain_existing(self, registry):
        """Test getting an existing domain."""
        registry.create_domain("test", "Test Domain")
        domain = registry.get_domain("test")

        assert domain is not None
        assert domain.name == "Test Domain"

    def test_get_domain_nonexistent(self, registry):
        """Test getting a nonexistent domain."""
        domain = registry.get_domain("nonexistent")

        assert domain is None

    def test_get_domain_case_insensitive(self, registry):
        """Test that get_domain is case insensitive."""
        registry.create_domain("test", "Test Domain")
        domain = registry.get_domain("TEST")

        assert domain is not None

    def test_get_domain_caches(self, registry):
        """Test that domain is cached after first load."""
        registry.create_domain("test", "Test Domain")
        domain1 = registry.get_domain("test")
        domain2 = registry.get_domain("test")

        assert domain1 is domain2


class TestDomainRegistryStatus:
    """Tests for domain status operations."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_get_domain_status(self, registry):
        """Test getting domain status."""
        registry.create_domain("test", "Test Domain")
        status = registry.get_domain_status("test")

        assert status["domain_id"] == "test"
        assert status["name"] == "Test Domain"
        assert status["status"] == DomainStatus.REQUESTED.value

    def test_get_domain_status_nonexistent(self, registry):
        """Test status for nonexistent domain."""
        status = registry.get_domain_status("nonexistent")

        assert "error" in status

    def test_update_domain_status(self, registry):
        """Test updating domain status."""
        registry.create_domain("test", "Test Domain")
        result = registry.update_domain_status("test", DomainStatus.ACTIVE.value)

        assert result is True
        domain = registry.get_domain("test")
        assert domain.status == DomainStatus.ACTIVE.value

    def test_update_domain_status_nonexistent(self, registry):
        """Test updating status of nonexistent domain."""
        result = registry.update_domain_status("nonexistent", DomainStatus.ACTIVE.value)

        assert result is False


class TestDomainRegistrySources:
    """Tests for source management."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    @pytest.fixture
    def sample_source(self):
        """Create sample source."""
        return DomainSource(
            source_id="src_001",
            source_type="arxiv",
            url_or_path="https://arxiv.org/abs/2301.12345",
            title="Test Paper",
        )

    def test_add_source(self, registry, sample_source):
        """Test adding a source to domain."""
        registry.create_domain("test", "Test Domain")
        result = registry.add_source("test", sample_source)

        assert result is True
        domain = registry.get_domain("test")
        assert len(domain.sources) == 1

    def test_add_source_nonexistent_domain(self, registry, sample_source):
        """Test adding source to nonexistent domain."""
        result = registry.add_source("nonexistent", sample_source)

        assert result is False

    def test_add_source_duplicate(self, registry, sample_source):
        """Test adding duplicate source."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        result = registry.add_source("test", sample_source)

        assert result is False

    def test_add_sources_batch(self, registry):
        """Test adding multiple sources."""
        registry.create_domain("test", "Test Domain")
        sources = [
            DomainSource(
                source_id=f"src_{i}",
                source_type="web",
                url_or_path=f"http://test{i}.com",
                title=f"Test Source {i}",
            )
            for i in range(3)
        ]

        added = registry.add_sources("test", sources)

        assert added == 3

    def test_approve_source(self, registry, sample_source):
        """Test approving a source."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        result = registry.approve_source("test", "src_001", "user_001")

        assert result is True
        domain = registry.get_domain("test")
        assert domain.sources[0].status == SourceStatus.APPROVED.value

    def test_approve_source_nonexistent(self, registry):
        """Test approving nonexistent source."""
        registry.create_domain("test", "Test Domain")
        result = registry.approve_source("test", "nonexistent", "user_001")

        assert result is False

    def test_reject_source(self, registry, sample_source):
        """Test rejecting a source."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        result = registry.reject_source("test", "src_001", reason="Not relevant")

        assert result is True
        domain = registry.get_domain("test")
        assert domain.sources[0].status == SourceStatus.REJECTED.value

    def test_mark_source_ingested(self, registry, sample_source):
        """Test marking source as ingested."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        result = registry.mark_source_ingested(
            "test",
            "src_001",
            chunks_created=100,
            perspective_breakdown={"pro": 50, "con": 50},
        )

        assert result is True
        domain = registry.get_domain("test")
        assert domain.sources[0].status == SourceStatus.INGESTED.value
        assert domain.total_chunks == 100

    def test_get_pending_sources(self, registry, sample_source):
        """Test getting pending sources."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        pending = registry.get_pending_sources("test")

        assert len(pending) == 1

    def test_get_approved_sources(self, registry, sample_source):
        """Test getting approved sources."""
        registry.create_domain("test", "Test Domain")
        registry.add_source("test", sample_source)
        registry.approve_source("test", "src_001", "user_001")
        approved = registry.get_approved_sources("test")

        assert len(approved) == 1


class TestDomainRegistryList:
    """Tests for listing domains."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_list_domains_empty(self, registry):
        """Test listing domains when empty."""
        domains = registry.list_domains()

        assert domains == []

    def test_list_domains_multiple(self, registry):
        """Test listing multiple domains."""
        registry.create_domain("domain1", "Domain 1")
        registry.create_domain("domain2", "Domain 2")

        domains = registry.list_domains()

        assert len(domains) == 2

    def test_list_domains_filter_by_status(self, registry):
        """Test listing domains filtered by status."""
        registry.create_domain("domain1", "Domain 1")
        registry.create_domain("domain2", "Domain 2")
        registry.update_domain_status("domain1", DomainStatus.ACTIVE.value)

        domains = registry.list_domains(status=DomainStatus.ACTIVE.value)

        assert len(domains) == 1


class TestDomainRegistryDelete:
    """Tests for domain deletion."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_delete_domain(self, registry):
        """Test deleting a domain."""
        registry.create_domain("test", "Test Domain")
        result = registry.delete_domain("test")

        assert result is True
        assert registry.get_domain("test") is None

    def test_delete_domain_nonexistent(self, registry):
        """Test deleting nonexistent domain."""
        result = registry.delete_domain("nonexistent")

        assert result is False


class TestDomainRegistryFileOperations:
    """Tests for file I/O operations."""

    def test_load_domain_corrupted_yaml(self):
        """Test loading domain with corrupted YAML."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()

            corrupted_file = Path(tmpdir) / "corrupted.yaml"
            corrupted_file.write_text("this is: not valid: yaml: [")

            registry = DomainRegistry(config, logger)
            domain = registry._load_domain("corrupted")

            assert domain is None

    def test_save_domain_creates_file(self):
        """Test that save creates YAML file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()

            registry = DomainRegistry(config, logger)
            domain = DomainConfig.create_new("test", "Test Domain")

            result = registry._save_domain(domain)

            assert result is True
            assert (Path(tmpdir) / "test.yaml").exists()

    def test_save_domain_error_handling(self):
        """Test save domain handles write errors."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()

            registry = DomainRegistry(config, logger)
            domain = DomainConfig.create_new("test", "Test Domain")

            with patch("builtins.open", side_effect=PermissionError("No write access")):
                result = registry._save_domain(domain)

                assert result is False


class TestDomainRegistryGetPendingApproved:
    """Tests for get pending and approved sources."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_get_pending_sources_empty(self, registry):
        """Test getting pending sources when domain has none."""
        registry.create_domain("test", "Test Domain")
        pending = registry.get_pending_sources("test")

        assert pending == []

    def test_get_pending_sources_nonexistent_domain(self, registry):
        """Test getting pending sources for nonexistent domain."""
        pending = registry.get_pending_sources("nonexistent")

        assert pending == []

    def test_get_approved_sources_empty(self, registry):
        """Test getting approved sources when domain has none."""
        registry.create_domain("test", "Test Domain")
        approved = registry.get_approved_sources("test")

        assert approved == []

    def test_get_approved_sources_nonexistent_domain(self, registry):
        """Test getting approved sources for nonexistent domain."""
        approved = registry.get_approved_sources("nonexistent")

        assert approved == []


class TestDomainRegistryCacheBehavior:
    """Tests for cache behavior."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_get_domain_loads_from_file_when_not_cached(self, registry):
        """Test domain is loaded from file when not in cache."""
        registry.create_domain("test", "Test Domain")

        registry._cache.clear()

        domain = registry.get_domain("test")

        assert domain is not None
        assert domain.name == "Test Domain"
        assert "test" in registry._cache


class TestDomainRegistrySourceDuplicate:
    """Tests for duplicate source handling."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_add_source_already_exists_logs_warning(self, registry):
        """Test adding duplicate source returns False."""
        source = DomainSource(
            source_id="src_001",
            source_type="arxiv",
            url_or_path="https://arxiv.org/abs/2301.12345",
            title="Test Paper",
        )

        registry.create_domain("test", "Test Domain")

        result1 = registry.add_source("test", source)
        result2 = registry.add_source("test", source)

        assert result1 is True
        assert result2 is False

        domain = registry.get_domain("test")
        assert len(domain.sources) == 1


class TestDomainRegistryDeleteEdgeCases:
    """Tests for delete edge cases."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_delete_domain_twice_returns_false(self, registry):
        """Test deleting already-deleted domain returns False."""
        registry.create_domain("test", "Test Domain")

        result1 = registry.delete_domain("test")
        result2 = registry.delete_domain("test")

        assert result1 is True
        assert result2 is False

    def test_delete_domain_file_error(self, registry):
        """Test delete_domain handles file deletion errors."""
        registry.create_domain("test", "Test Domain")

        with patch.object(Path, "unlink", side_effect=PermissionError("Access denied")):
            result = registry.delete_domain("test")

            assert result is False


class TestDomainRegistryApprovalNotRequired:
    """Tests for auto-approval when approval_required=False."""

    def test_add_source_auto_approved_when_approval_not_required(self):
        """Test source is auto-approved when approval_required=False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            config["perspectives"]["domains"]["approval_required"] = False
            logger = create_test_logger()

            registry = DomainRegistry(config, logger)
            registry.create_domain("test", "Test Domain")

            source = DomainSource(
                source_id="src_001",
                source_type="arxiv",
                url_or_path="https://arxiv.org/abs/2301.12345",
                title="Test Paper",
            )

            result = registry.add_source("test", source)

            assert result is True
            domain = registry.get_domain("test")
            assert domain.sources[0].status == SourceStatus.APPROVED.value


class TestDomainRegistryNotFoundPaths:
    """Tests for not-found error paths."""

    @pytest.fixture
    def registry(self):
        """Create registry for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = create_test_logger()
            yield DomainRegistry(config, logger)

    def test_approve_source_domain_not_found(self, registry):
        """Test approve_source returns False when domain not found."""
        result = registry.approve_source("nonexistent", "src_001", "user_001")

        assert result is False

    def test_reject_source_not_found(self, registry):
        """Test reject_source returns False when source not found."""
        registry.create_domain("test", "Test Domain")

        result = registry.reject_source("test", "nonexistent_source", reason="Test")

        assert result is False

    def test_reject_source_domain_not_found(self, registry):
        """Test reject_source returns False when domain not found."""
        result = registry.reject_source("nonexistent", "src_001", reason="Test")

        assert result is False

    def test_mark_source_ingested_not_found(self, registry):
        """Test mark_source_ingested returns False when source not found."""
        registry.create_domain("test", "Test Domain")

        result = registry.mark_source_ingested(
            "test", "nonexistent_source", chunks_created=10
        )

        assert result is False

    def test_mark_source_ingested_domain_not_found(self, registry):
        """Test mark_source_ingested returns False when domain not found."""
        result = registry.mark_source_ingested(
            "nonexistent", "src_001", chunks_created=10
        )

        assert result is False

    def test_reject_source_not_found(self, registry):
        """Test reject_source returns False when source not found."""
        registry.create_domain("test", "Test Domain")

        result = registry.reject_source("test", "nonexistent_source", reason="Test")

        assert result is False

    def test_mark_source_ingested_not_found(self, registry):
        """Test mark_source_ingested returns False when source not found."""
        registry.create_domain("test", "Test Domain")

        result = registry.mark_source_ingested(
            "test", "nonexistent_source", chunks_created=10
        )

        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
