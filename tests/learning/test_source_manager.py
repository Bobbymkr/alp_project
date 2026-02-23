"""
Tests for ALP Learning Module - Source Manager

Tests cover:
- Source creation and validation
- Trust score management
- Auto-learn settings
- Crawling status
"""

import pytest
from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.source_manager import (
    SourceManager,
    SourceValidationError,
)
from src.learning.models import ApprovedSource, SourceType


class TestSourceCreation:
    """Tests for source creation."""

    @pytest.mark.asyncio
    async def test_add_source_success(
        self, db_session: AsyncSession, sample_source_data
    ):
        """Test successful source creation."""
        manager = SourceManager(db_session)

        source = await manager.add_source(
            source_type=sample_source_data["source_type"],
            identifier=sample_source_data["identifier"],
            name=sample_source_data["name"],
            auto_learn=sample_source_data["auto_learn"],
            domains=sample_source_data["domains"],
            trust_score=sample_source_data["trust_score"],
        )

        assert source is not None
        assert source.id is not None
        assert source.source_type == sample_source_data["source_type"]
        assert source.name == sample_source_data["name"]
        assert source.auto_learn == sample_source_data["auto_learn"]

    @pytest.mark.asyncio
    async def test_add_source_minimal(self, db_session: AsyncSession):
        """Test source creation with minimal data."""
        manager = SourceManager(db_session)

        source = await manager.add_source(
            source_type=SourceType.ARXIV_CATEGORY,
            identifier="cs.AI",
            name="AI Papers",
        )

        assert source is not None
        assert source.auto_learn == True  # default
        assert float(source.trust_score) == 0.8  # default

    @pytest.mark.asyncio
    async def test_add_source_missing_identifier(self, db_session: AsyncSession):
        """Test that missing identifier is rejected."""
        manager = SourceManager(db_session)

        with pytest.raises(SourceValidationError, match="Identifier is required"):
            await manager.add_source(
                source_type=SourceType.YOUTUBE_CHANNEL,
                identifier="",
                name="Test Source",
            )

    @pytest.mark.asyncio
    async def test_add_source_missing_name(self, db_session: AsyncSession):
        """Test that missing name is rejected."""
        manager = SourceManager(db_session)

        with pytest.raises(SourceValidationError, match="Name is required"):
            await manager.add_source(
                source_type=SourceType.YOUTUBE_CHANNEL,
                identifier="test123",
                name="",
            )

    @pytest.mark.asyncio
    async def test_add_source_invalid_trust_score(self, db_session: AsyncSession):
        """Test that invalid trust scores are rejected."""
        manager = SourceManager(db_session)

        with pytest.raises(SourceValidationError, match="(?i)trust score"):
            await manager.add_source(
                source_type=SourceType.YOUTUBE_CHANNEL,
                identifier="test123",
                name="Test",
                trust_score=1.5,  # Invalid: > 1
            )

    @pytest.mark.asyncio
    async def test_add_source_invalid_domain(self, db_session: AsyncSession):
        """Test that invalid domains are rejected."""
        manager = SourceManager(db_session)

        with pytest.raises(SourceValidationError, match="Invalid domains"):
            await manager.add_source(
                source_type=SourceType.YOUTUBE_CHANNEL,
                identifier="test123",
                name="Test",
                domains=["invalid_domain"],
            )

    @pytest.mark.asyncio
    async def test_add_duplicate_source_fails(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test that duplicate sources are rejected."""
        manager = SourceManager(db_session)

        with pytest.raises(SourceValidationError, match="already exists"):
            await manager.add_source(
                source_type=sample_source.source_type,
                identifier=sample_source.identifier,
                name="Different Name",
            )


class TestSourceRetrieval:
    """Tests for source retrieval."""

    @pytest.mark.asyncio
    async def test_get_source_by_id(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test retrieving source by ID."""
        manager = SourceManager(db_session)

        retrieved = await manager.get_source(sample_source.id)

        assert retrieved is not None
        assert retrieved.id == sample_source.id

    @pytest.mark.asyncio
    async def test_get_source_by_identifier(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test retrieving source by identifier."""
        manager = SourceManager(db_session)

        retrieved = await manager.get_source_by_identifier(
            sample_source.source_type,
            sample_source.identifier,
        )

        assert retrieved is not None
        assert retrieved.id == sample_source.id

    @pytest.mark.asyncio
    async def test_list_sources(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test listing sources."""
        manager = SourceManager(db_session)

        sources = await manager.list_sources()

        assert len(sources) >= 1
        assert any(s.id == sample_source.id for s in sources)

    @pytest.mark.asyncio
    async def test_list_sources_by_type(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test filtering sources by type."""
        manager = SourceManager(db_session)

        youtube_sources = await manager.list_sources(
            source_type=SourceType.YOUTUBE_CHANNEL
        )
        arxiv_sources = await manager.list_sources(
            source_type=SourceType.ARXIV_CATEGORY
        )

        assert any(s.id == sample_source.id for s in youtube_sources)
        assert not any(s.id == sample_source.id for s in arxiv_sources)

    @pytest.mark.asyncio
    async def test_list_auto_learn_only(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test filtering for auto-learn sources only."""
        manager = SourceManager(db_session)

        auto_sources = await manager.list_sources(auto_learn_only=True)

        assert any(s.id == sample_source.id for s in auto_sources)


class TestSourceUpdate:
    """Tests for source updates."""

    @pytest.mark.asyncio
    async def test_update_source_name(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test updating source name."""
        manager = SourceManager(db_session)

        updated = await manager.update_source(
            sample_source.id,
            name="New Name",
        )

        assert updated is not None
        assert updated.name == "New Name"

    @pytest.mark.asyncio
    async def test_update_source_auto_learn(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test updating auto_learn setting."""
        manager = SourceManager(db_session)

        updated = await manager.update_source(
            sample_source.id,
            auto_learn=False,
        )

        assert updated is not None
        assert updated.auto_learn == False

    @pytest.mark.asyncio
    async def test_update_trust_score(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test adjusting trust score."""
        manager = SourceManager(db_session)

        updated = await manager.update_trust_score(sample_source.id, adjustment=0.05)

        assert updated is not None
        assert abs(float(updated.trust_score) - 0.95) < 0.001

    @pytest.mark.asyncio
    async def test_update_trust_score_capped(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test that trust score is capped at 1.0."""
        manager = SourceManager(db_session)

        # Try to increase beyond 1.0
        updated = await manager.update_trust_score(sample_source.id, adjustment=0.5)

        assert float(updated.trust_score) == 1.0

    @pytest.mark.asyncio
    async def test_decrease_trust_score(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test decreasing trust score."""
        manager = SourceManager(db_session)

        updated = await manager.update_trust_score(sample_source.id, adjustment=-0.2)

        assert float(updated.trust_score) == 0.7


class TestSourceRemoval:
    """Tests for source removal."""

    @pytest.mark.asyncio
    async def test_remove_source(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test removing a source."""
        manager = SourceManager(db_session)
        source_id = sample_source.id

        result = await manager.remove_source(source_id)

        assert result is True

        # Verify it's gone
        retrieved = await manager.get_source(source_id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_remove_nonexistent_source(self, db_session: AsyncSession):
        """Test removing a nonexistent source."""
        manager = SourceManager(db_session)

        result = await manager.remove_source("nonexistent-id")

        assert result is False


class TestCrawlTracking:
    """Tests for crawling status tracking."""

    @pytest.mark.asyncio
    async def test_record_successful_crawl(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test recording a successful crawl."""
        manager = SourceManager(db_session)

        # Set error count
        sample_source.crawl_error_count = 3
        await db_session.flush()

        updated = await manager.record_crawl(sample_source.id, success=True)

        assert updated.crawl_error_count == 0
        assert updated.last_crawled_at is not None

    @pytest.mark.asyncio
    async def test_record_failed_crawl(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test recording a failed crawl."""
        manager = SourceManager(db_session)

        updated = await manager.record_crawl(sample_source.id, success=False)

        assert updated.crawl_error_count == 1

    @pytest.mark.asyncio
    async def test_get_sources_for_crawling(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test getting sources that need crawling."""
        manager = SourceManager(db_session)

        sources = await manager.get_sources_for_crawling()

        # Should include our source since it hasn't been crawled
        assert any(s.id == sample_source.id for s in sources)


class TestSourceUtilities:
    """Tests for utility methods."""

    @pytest.mark.asyncio
    async def test_is_approved(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test checking if source is approved."""
        manager = SourceManager(db_session)

        is_approved = await manager.is_approved(
            sample_source.source_type,
            sample_source.identifier,
        )

        assert is_approved is True

    @pytest.mark.asyncio
    async def test_should_auto_approve(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test checking if source should auto-approve."""
        manager = SourceManager(db_session)

        should_auto = await manager.should_auto_approve(
            sample_source.source_type,
            sample_source.identifier,
        )

        assert should_auto is True  # sample_source has auto_learn=True

    @pytest.mark.asyncio
    async def test_get_statistics(
        self, db_session: AsyncSession, sample_source: ApprovedSource
    ):
        """Test getting source statistics."""
        manager = SourceManager(db_session)

        stats = await manager.get_source_statistics()

        assert stats["total"] >= 1
        assert "by_type" in stats
        assert stats["auto_learn_enabled"] >= 1
