"""Queue management commands for the learning CLI."""

from typing import Optional

import click
from rich.prompt import Confirm
from rich.table import Table

from src.learning.commands.shared import async_command, console, learning


@learning.group()
@click.pass_context
def queue(ctx: click.Context) -> None:
    """Manage resource approval queue."""


@queue.command("show")
@click.option("--limit", "-l", default=20)
@click.option("--goal", "-g", help="Filter by goal ID")
@click.pass_context
@async_command
async def queue_show(ctx: click.Context, limit: int, goal: Optional[str]) -> None:
    """Show pending resources awaiting approval."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            resources = await manager.get_pending_resources(limit=limit, goal_id=goal)

            if not resources:
                console.print("[yellow]No pending resources.[/yellow]")
                return

            table = Table(title=f"Pending Resources ({len(resources)} total)")
            table.add_column("ID", style="dim", width=8)
            table.add_column("Title", width=40)
            table.add_column("Source", width=20)
            table.add_column("Relevance", width=10)

            for resource in resources:
                table.add_row(
                    str(resource.id)[:8],
                    f"{resource.title[:40]}..." if len(resource.title) > 40 else resource.title,
                    resource.author_or_channel[:20] if resource.author_or_channel else "N/A",
                    f"{float(resource.relevance_score):.2f}"
                    if resource.relevance_score
                    else "N/A",
                )

            console.print(table)
            console.print("\n[dim]Use /queue approve <id> or /queue reject <id>[/dim]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@queue.command("approve")
@click.argument("resource_id")
@click.pass_context
@async_command
async def queue_approve(ctx: click.Context, resource_id: str) -> None:
    """Approve a resource for learning."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            result = await manager.approve_resource(resource_id)
            if result:
                console.print(f"[green]Resource {resource_id} approved.[/green]")
            else:
                console.print(f"[red]Failed to approve resource {resource_id}.[/red]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@queue.command("reject")
@click.argument("resource_id")
@click.pass_context
@async_command
async def queue_reject(ctx: click.Context, resource_id: str) -> None:
    """Reject a resource."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            result = await manager.reject_resource(resource_id)
            if result:
                console.print(f"[yellow]Resource {resource_id} rejected.[/yellow]")
            else:
                console.print(f"[red]Failed to reject resource {resource_id}.[/red]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@queue.command("approve-all")
@click.option("--goal", "-g", help="Only approve resources for this goal")
@click.option("--min-relevance", type=float, help="Minimum relevance score")
@click.pass_context
@async_command
async def queue_approve_all(
    ctx: click.Context,
    goal: Optional[str],
    min_relevance: Optional[float],
) -> None:
    """Approve all pending resources."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    if not Confirm.ask("Approve ALL pending resources?"):
        return

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            count = await manager.approve_all_pending(
                goal_id=goal,
                min_relevance=min_relevance,
            )
            console.print(f"[green]Approved {count} resources.[/green]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
