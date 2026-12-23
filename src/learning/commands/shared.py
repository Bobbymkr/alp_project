"""Shared helpers for the learning CLI command modules."""

import asyncio
import functools
import logging
from collections.abc import Callable
from typing import Any

import click
from rich.console import Console

console = Console()
logger = logging.getLogger(__name__)

DOMAIN_CHOICES = ["technology", "finance", "health", "business"]
SOURCE_TYPE_CHOICES = [
    "arxiv_category",
    "arxiv_author",
    "youtube_channel",
    "youtube_playlist",
    "podcast_rss",
    "blog_rss",
    "web_domain",
    "manual_upload",
]


def async_command(func: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap async click commands so they run in a synchronous CLI."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return asyncio.run(func(*args, **kwargs))

    return wrapper


@click.group()
@click.pass_context
def learning(ctx: click.Context) -> None:
    """Autonomous learning commands."""
    ctx.ensure_object(dict)

    # Auto-initialize the SQLite database on first CLI invocation.
    # This is a lightweight, idempotent operation (CREATE TABLE IF NOT EXISTS).
    if ctx.invoked_subcommand is not None:
        from src.learning.database import init_database

        db = init_database()
        # Create tables synchronously so every sub-command finds a ready DB.
        asyncio.run(db.create_tables())
