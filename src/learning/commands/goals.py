"""Goal management commands for the learning CLI."""

from datetime import datetime, timedelta
from typing import Optional

import click
from rich.panel import Panel
from rich.table import Table

from src.learning.commands.shared import DOMAIN_CHOICES, async_command, console, learning


@learning.group()
@click.pass_context
def goal(ctx: click.Context) -> None:
    """Manage learning goals."""


@goal.command("add")
@click.argument("description")
@click.option("--deadline", "-d", help="Deadline (YYYY-MM-DD or 'in X days')")
@click.option(
    "--domains",
    "-D",
    multiple=True,
    type=click.Choice(DOMAIN_CHOICES),
)
@click.option("--no-decompose", is_flag=True, help="Skip automatic goal decomposition")
@click.pass_context
@async_command
async def goal_add(
    ctx: click.Context,
    description: str,
    deadline: str,
    domains: tuple[str, ...],
    no_decompose: bool,
) -> None:
    """Create a new learning goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_decomposer import GoalDecomposer
    from src.learning.goal_engine import GoalEngine

    if not deadline:
        deadline_dt = datetime.utcnow() + timedelta(days=30)
    elif deadline.startswith("in "):
        days = int(deadline.split()[1])
        deadline_dt = datetime.utcnow() + timedelta(days=days)
    else:
        deadline_dt = datetime.strptime(deadline, "%Y-%m-%d")

    if not domains:
        domains = ("technology",)

    try:
        db = get_db_manager()
        async with db.session() as session:
            decomposer = GoalDecomposer(chat_engine=None)
            engine = GoalEngine(session, decomposer=decomposer)

            created_goal = await engine.create_goal(
                description=description,
                deadline=deadline_dt,
                domains=list(domains),
                auto_decompose=not no_decompose,
            )

            console.print("[green]Goal created successfully![/green]")
            console.print(f"  ID: {created_goal.id}")
            console.print(f"  Description: {created_goal.description}")
            console.print(f"  Deadline: {created_goal.deadline.strftime('%Y-%m-%d')}")
            console.print(f"  Domains: {', '.join(created_goal.domains)}")
            console.print(f"  Days remaining: {created_goal.days_remaining()}")

            if created_goal.decomposition:
                console.print("\n[cyan]Sub-topics:[/cyan]")
                for index, topic in enumerate(created_goal.decomposition.sub_topics[:5]):
                    console.print(f"  {index + 1}. {topic}")

                if len(created_goal.decomposition.sub_topics) > 5:
                    remaining = len(created_goal.decomposition.sub_topics) - 5
                    console.print(f"  ... and {remaining} more")

    except Exception as exc:
        console.print(f"[red]Error creating goal: {exc}[/red]")


@goal.command("list")
@click.option(
    "--status",
    "-s",
    type=click.Choice(["active", "paused", "completed", "failed"]),
)
@click.option("--limit", "-l", default=20)
@click.pass_context
@async_command
async def goal_list(ctx: click.Context, status: Optional[str], limit: int) -> None:
    """List all learning goals."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine
    from src.learning.models import GoalStatus

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            status_enum = GoalStatus(status) if status else None
            goals = await engine.list_goals(status=status_enum, limit=limit)

            if not goals:
                console.print("[yellow]No goals found.[/yellow]")
                return

            table = Table(title=f"Learning Goals ({len(goals)} total)")
            table.add_column("ID", style="dim", width=8)
            table.add_column("Status", width=10)
            table.add_column("Description", width=40)
            table.add_column("Progress", width=10)
            table.add_column("Deadline", width=12)

            status_colors = {
                "active": "green",
                "paused": "yellow",
                "completed": "blue",
                "failed": "red",
            }

            for listed_goal in goals:
                status_value = listed_goal.status.value if listed_goal.status else "unknown"
                color = status_colors.get(status_value, "white")
                description = (
                    f"{listed_goal.description[:40]}..."
                    if len(listed_goal.description) > 40
                    else listed_goal.description
                )

                table.add_row(
                    str(listed_goal.id)[:8],
                    f"[{color}]{status_value.upper()}[/{color}]",
                    description,
                    f"{float(listed_goal.progress_percent):.1f}%",
                    listed_goal.deadline.strftime("%Y-%m-%d")
                    if listed_goal.deadline
                    else "N/A",
                )

            console.print(table)

    except Exception as exc:
        console.print(f"[red]Error listing goals: {exc}[/red]")


@goal.command("status")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_status(ctx: click.Context, goal_id: str) -> None:
    """Show detailed status of a goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            current_goal = await engine.get_goal(goal_id)

            if not current_goal:
                console.print(f"[red]Goal {goal_id} not found.[/red]")
                return

            console.print(
                Panel(
                    f"[bold]{current_goal.description}[/bold]",
                    title=f"Goal {current_goal.id[:8]}",
                    subtitle=(
                        "Status: "
                        f"{current_goal.status.value if current_goal.status else 'unknown'}"
                    ),
                )
            )

            info_table = Table(show_header=False)
            info_table.add_column("Key", style="cyan")
            info_table.add_column("Value")
            info_table.add_row(
                "Status",
                current_goal.status.value if current_goal.status else "N/A",
            )
            info_table.add_row("Domains", ", ".join(current_goal.domains or []))
            info_table.add_row("Progress", f"{float(current_goal.progress_percent):.1f}%")
            info_table.add_row(
                "Resources",
                f"{current_goal.resources_consumed}/{current_goal.resources_total}",
            )
            info_table.add_row(
                "Deadline",
                current_goal.deadline.strftime("%Y-%m-%d")
                if current_goal.deadline
                else "N/A",
            )
            info_table.add_row("Days Remaining", str(current_goal.days_remaining()))

            if current_goal.last_evaluation_score:
                color = "green" if current_goal.evaluation_passed else "red"
                info_table.add_row(
                    "Last Evaluation",
                    f"[{color}]{float(current_goal.last_evaluation_score):.1%}[/{color}]",
                )

            console.print(info_table)

            if current_goal.decomposition and current_goal.decomposition.sub_topics:
                console.print("\n[cyan]Sub-topics:[/cyan]")
                for index, topic in enumerate(current_goal.decomposition.sub_topics):
                    console.print(f"  {index + 1}. {topic}")

            if current_goal.key_insights:
                console.print("\n[green]Key Insights:[/green]")
                for insight in current_goal.key_insights[:5]:
                    console.print(f"  - {insight[:80]}...")

            if current_goal.action_items:
                console.print("\n[yellow]Action Items:[/yellow]")
                for action in current_goal.action_items[:5]:
                    console.print(f"  - {action[:80]}...")

    except Exception as exc:
        console.print(f"[red]Error getting goal status: {exc}[/red]")


@goal.command("pause")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_pause(ctx: click.Context, goal_id: str) -> None:
    """Pause a learning goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            result = await engine.pause_goal(goal_id)
            if result:
                console.print(f"[yellow]Goal {goal_id} paused.[/yellow]")
            else:
                console.print(f"[red]Failed to pause goal {goal_id}.[/red]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@goal.command("resume")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_resume(ctx: click.Context, goal_id: str) -> None:
    """Resume a paused goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            result = await engine.resume_goal(goal_id)
            if result:
                console.print(f"[green]Goal {goal_id} resumed.[/green]")
            else:
                console.print(f"[red]Failed to resume goal {goal_id}.[/red]")

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
