"""Shared helpers for the learning CLI command modules."""

import asyncio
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

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return asyncio.run(func(*args, **kwargs))

    return wrapper


@click.group()
@click.pass_context
def learning(ctx: click.Context) -> None:
    """Autonomous learning commands."""
    ctx.ensure_object(dict)
