"""
Test fixtures for ALP Learning Module
"""

import asyncio
import os
import pytest
import pytest_asyncio
from datetime import datetime, timezone, timedelta
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.models import (
    Goal,
    GoalStatus,
    ApprovedSource,
    SourceType,
    DiscoveredResource,
    ResourceStatus,
    ResourceGoalMapping,
    LearnedResource,
)
from src.learning.database import DatabaseManager, DatabaseConfig


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    import uuid

    test_db = f"./data/test_learning_{uuid.uuid4().hex}.db"

    config = DatabaseConfig(db_path=test_db, echo=False)
    manager = DatabaseManager(config)
    await manager.create_tables()

    async with manager.session() as session:
        yield session

    await manager.close()

    import asyncio

    await asyncio.sleep(0.1)

    if os.path.exists(test_db):
        try:
            os.remove(test_db)
        except PermissionError:
            pass


@pytest.fixture
def sample_goal_data():
    return {
        "description": "Master DeFi yield strategies",
        "deadline": datetime.now(timezone.utc) + timedelta(days=30),
        "domains": ["finance"],
    }


@pytest.fixture
def sample_source_data():
    return {
        "source_type": SourceType.YOUTUBE_CHANNEL,
        "identifier": "UCabcd123456",
        "name": "Finematics",
        "auto_learn": True,
        "domains": ["finance"],
        "trust_score": 0.90,
    }


@pytest_asyncio.fixture
async def sample_goal(db_session: AsyncSession, sample_goal_data) -> Goal:
    goal = Goal(
        description=sample_goal_data["description"],
        deadline=sample_goal_data["deadline"],
        domains=sample_goal_data["domains"],
        status=GoalStatus.ACTIVE,
    )
    db_session.add(goal)
    await db_session.flush()
    return goal


@pytest_asyncio.fixture
async def sample_source(db_session: AsyncSession, sample_source_data) -> ApprovedSource:
    source = ApprovedSource(
        source_type=sample_source_data["source_type"],
        identifier=sample_source_data["identifier"],
        name=sample_source_data["name"],
        auto_learn=sample_source_data["auto_learn"],
        domains=sample_source_data["domains"],
        trust_score=sample_source_data["trust_score"],
    )
    db_session.add(source)
    await db_session.flush()
    return source


@pytest_asyncio.fixture
async def sample_resource(
    db_session: AsyncSession,
    sample_source: ApprovedSource,
    sample_goal: Goal,
) -> DiscoveredResource:
    resource = DiscoveredResource(
        source_type=SourceType.YOUTUBE_CHANNEL,
        title="Introduction to DeFi Yield Farming",
        url="https://youtube.com/watch?v=test123",
        author_or_channel="Finematics",
        relevance_score=0.95,
        from_approved_source=True,
        approved_source_id=sample_source.id,
        status=ResourceStatus.PENDING_APPROVAL,
    )
    db_session.add(resource)
    await db_session.flush()

    mapping = ResourceGoalMapping(
        resource_id=resource.id,
        goal_id=sample_goal.id,
        relevance_to_goal=0.95,
    )
    db_session.add(mapping)
    await db_session.flush()
    return resource


@pytest_asyncio.fixture
async def sample_learned_resource(
    db_session: AsyncSession,
    sample_resource: DiscoveredResource,
    sample_goal: Goal,
) -> LearnedResource:
    learned = LearnedResource(
        original_resource_id=sample_resource.id,
        goal_id=sample_goal.id,
        source_type=sample_resource.source_type,
        title=sample_resource.title,
        author_or_channel=sample_resource.author_or_channel,
        url=sample_resource.url,
        key_insights=["Insight 1", "Insight 2"],
        action_items=["Action 1"],
        decision_frameworks=["Framework 1"],
    )
    db_session.add(learned)
    await db_session.flush()
    return learned
