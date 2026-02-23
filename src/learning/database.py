"""
Database Layer for ALP Learning Module

Provides async SQLite database management with:
- Connection pooling via aiosqlite
- Automatic table creation
- Session context managers
- Transaction management
- Migration support

Design Decisions:
- SQLite for Phase 1 (simpler setup, no external dependencies)
- Async-first design (compatible with FastAPI)
- Easy upgrade path to PostgreSQL (change connection string)
- Connection pooling for performance
- Automatic schema creation on startup

Usage:
    from src.learning.database import get_session, init_db, close_db

    # Initialize on startup
    await init_db()

    # Use in endpoints/services
    async with get_session() as session:
        goal = await session.get(Goal, goal_id)

    # Cleanup on shutdown
    await close_db()
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
    AsyncEngine,
)
from sqlalchemy import text

from src.learning.models import Base

logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Database configuration."""

    def __init__(
        self,
        db_path: str = "./data/learning.db",
        echo: bool = False,
        pool_size: int = 5,
    ):
        self.db_path = Path(db_path)
        self.echo = echo
        self.pool_size = pool_size

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.url = f"sqlite+aiosqlite:///{self.db_path}"


class DatabaseManager:
    """
    Async database manager for SQLite.

    Handles:
    - Engine creation and disposal
    - Session factory management
    - Schema initialization
    - Connection health checks
    """

    _instance: Optional["DatabaseManager"] = None

    def __init__(self, config: Optional[DatabaseConfig] = None):
        self.config = config or DatabaseConfig()
        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker] = None

    @classmethod
    def get_instance(cls, config: Optional[DatabaseConfig] = None) -> "DatabaseManager":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls(config)
        return cls._instance

    @classmethod
    def reset_instance(cls):
        """Reset singleton (useful for testing)."""
        cls._instance = None

    @property
    def engine(self) -> AsyncEngine:
        """Get or create engine."""
        if self._engine is None:
            self._engine = create_async_engine(
                self.config.url,
                echo=self.config.echo,
                pool_size=self.config.pool_size,
                pool_pre_ping=True,
            )
            logger.info(f"Created database engine: {self.config.db_path}")
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker:
        """Get or create session factory."""
        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )
        return self._session_factory

    async def create_tables(self):
        """Create all tables if they don't exist."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created/verified")

    async def drop_tables(self):
        """Drop all tables (useful for testing)."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            logger.warning("All database tables dropped")

    async def health_check(self) -> bool:
        """Check database connectivity."""
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def close(self):
        """Dispose of the engine and close all connections."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("Database engine disposed")

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Context manager for database sessions.

        Automatically handles:
        - Session creation
        - Transaction commit on success
        - Transaction rollback on error
        - Session cleanup

        Yields:
            AsyncSession: The database session
        """
        session = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


_db_manager: Optional[DatabaseManager] = None


def init_database(config: Optional[DatabaseConfig] = None) -> DatabaseManager:
    """
    Initialize the database manager.

    Args:
        config: Optional database configuration

    Returns:
        DatabaseManager: The database manager instance
    """
    global _db_manager
    _db_manager = DatabaseManager.get_instance(config)
    return _db_manager


def get_db_manager() -> DatabaseManager:
    """
    Get the database manager instance.

    Raises:
        RuntimeError: If database not initialized
    """
    if _db_manager is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    return _db_manager


async def init_db(config: Optional[DatabaseConfig] = None) -> DatabaseManager:
    """
    Initialize database and create tables.

    This should be called once on application startup.

    Args:
        config: Optional database configuration

    Returns:
        DatabaseManager: The initialized database manager
    """
    manager = init_database(config)
    await manager.create_tables()
    logger.info("Database initialized successfully")
    return manager


async def close_db():
    """
    Close database connections.

    This should be called on application shutdown.
    """
    global _db_manager
    if _db_manager:
        await _db_manager.close()
        _db_manager = None
        logger.info("Database closed")


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting database sessions.

    Usage:
        async with get_session() as session:
            goal = await session.get(Goal, goal_id)
    """
    manager = get_db_manager()
    async with manager.session() as session:
        yield session


async def get_session_dependency() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.

    Usage:
        @app.get("/goals/{goal_id}")
        async def get_goal(goal_id: str, session: AsyncSession = Depends(get_session_dependency)):
            ...
    """
    async with get_session() as session:
        yield session
