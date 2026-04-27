"""Source management commands for the learning CLI."""

import click
from rich.prompt import Confirm
from rich.table import Table

from src.learning.commands.shared import (
    DOMAIN_CHOICES,
    SOURCE_TYPE_CHOICES,
    async_command,
    console,
    learning,
)


@learning.group()
@click.pass_context
def source(ctx: click.Context) -> None:
    """Manage approved sources."""


@source.command("add")
@click.argument("source_type", type=click.Choice(SOURCE_TYPE_CHOICES))
@click.option(
    "--identifier",
    "-i",
    required=True,
    help="Channel ID, RSS URL, or category",
)
@click.option("--name", "-n", required=True, help="Friendly name")
@click.option(
    "--auto-learn",
    is_flag=True,
    help="Auto-approve resources from this source",
)
@click.option(
    "--domains",
    "-D",
    multiple=True,
    type=click.Choice(DOMAIN_CHOICES),
)
@click.option("--trust", "-t", type=float, default=0.8, help="Trust score (0-1)")
@click.pass_context
@async_command
async def source_add(
    ctx: click.Context,
    source_type: str,
    identifier: str,
    name: str,
    auto_learn: bool,
    domains: tuple[str, ...],
    trust: float,
) -> None:
    """Add an approved source for learning."""
    from src.learning.database import get_db_manager
    from src.learning.models import SourceType
    from src.learning.source_manager import SourceManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = SourceManager(session)
            created_source = await manager.add_source(
                source_type=SourceType(source_type),
                identifier=identifier,
                name=name,
                auto_learn=auto_learn,
                domains=list(domains) if domains else None,
                trust_score=trust,
            )

            console.print("[green]Source added successfully![/green]")
            console.print(f"  ID: {created_source.id}")
            console.print(f"  Type: {source_type}")
            console.print(f"  Name: {name}")
            console.print(f"  Auto-learn: {'Yes' if auto_learn else 'No'}")
            console.print(f"  Trust: {trust:.2f}")

    except Exception as exc:
        console.print(f"[red]Error adding source: {exc}[/red]")


@source.command("list")
@click.pass_context
@async_command
async def source_list(ctx: click.Context) -> None:
    """List all approved sources."""
    from src.learning.database import get_db_manager
    from src.learning.source_manager import SourceManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = SourceManager(session)
            sources = await manager.list_sources(limit=100)

            if not sources:
                console.print("[yellow]No approved sources found.[/yellow]")
                return

            table = Table(title=f"Approved Sources ({len(sources)} total)")
            table.add_column("ID", style="dim", width=8)
            table.add_column("Name", width=25)
            table.add_column("Type", width=15)
            table.add_column("Auto-learn", width=10)
            table.add_column("Trust", width=6)

            for approved_source in sources:
                auto_value = "[green]Yes[/green]" if approved_source.auto_learn else "[dim]No[/dim]"
                table.add_row(
                    str(approved_source.id)[:8],
                    approved_source.name[:25],
                    approved_source.source_type.value if approved_source.source_type else "N/A",
                    auto_value,
                    f"{float(approved_source.trust_score):.2f}"
                    if approved_source.trust_score
                    else "0.80",
                )

            console.print(table)

    except Exception as exc:
        console.print(f"[red]Error listing sources: {exc}[/red]")


@source.command("remove")
@click.argument("source_id")
@click.pass_context
@async_command
async def source_remove(ctx: click.Context, source_id: str) -> None:
    """Remove an approved source."""
    from src.learning.database import get_db_manager
    from src.learning.source_manager import SourceManager

    if not Confirm.ask(f"Are you sure you want to remove source {source_id}?"):
        return

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = SourceManager(session)
            result = await manager.remove_source(source_id)
            if result:
                console.print(f"[green]Source {source_id} removed.[/green]")
            else:
                console.print(f"[red]Source {source_id} not found.[/red]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
