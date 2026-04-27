"""Learning status commands for the learning CLI."""

import click
from rich.panel import Panel

from src.learning.commands.shared import async_command, console, learning


@learning.group()
@click.pass_context
def learn(ctx: click.Context) -> None:
    """Learning status and insights."""


@learn.command("status")
@click.pass_context
@async_command
async def learn_status(ctx: click.Context) -> None:
    """Show current learning status."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine
    from src.learning.learning_processor import LearningProcessor
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            goal_engine = GoalEngine(session)
            queue_manager = QueueManager(session)
            processor = LearningProcessor(session)

            goal_stats = await goal_engine.get_statistics()
            queue_stats = await queue_manager.get_queue_statistics()
            processing_stats = await processor.get_processing_statistics()

            console.print(Panel("[bold]Learning Status[/bold]", expand=False))

            console.print("\n[cyan]Goals:[/cyan]")
            console.print(f"  Active: {goal_stats.get('active', 0)}")
            console.print(f"  Paused: {goal_stats.get('paused', 0)}")
            console.print(f"  Completed: {goal_stats.get('completed', 0)}")
            console.print(f"  Failed: {goal_stats.get('failed', 0)}")

            console.print("\n[cyan]Queue:[/cyan]")
            console.print(f"  Pending: {queue_stats.get('pending_approval', 0)}")
            console.print(
                f"  Approved: {queue_stats.get('by_status', {}).get('approved', 0)}"
            )
            console.print(
                "  Auto-approved: "
                f"{queue_stats.get('by_status', {}).get('auto_approved', 0)}"
            )

            console.print("\n[cyan]Processing:[/cyan]")
            console.print(
                f"  Queued: {processing_stats.get('by_status', {}).get('queued', 0)}"
            )
            console.print(
                "  Processing: "
                f"{processing_stats.get('by_status', {}).get('processing', 0)}"
            )
            console.print(
                "  Completed: "
                f"{processing_stats.get('by_status', {}).get('completed', 0)}"
            )
            console.print(
                f"  Failed: {processing_stats.get('by_status', {}).get('failed', 0)}"
            )

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@learn.command("insights")
@click.argument("goal_id")
@click.option("--limit", "-l", default=10)
@click.pass_context
@async_command
async def learn_insights(ctx: click.Context, goal_id: str, limit: int) -> None:
    """Show insights learned for a goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            insights = await engine.get_insights(goal_id, limit=limit)

            if not insights:
                console.print(f"[yellow]No insights found for goal {goal_id}.[/yellow]")
                return

            console.print(
                Panel(f"[bold]Insights for Goal: {goal_id[:8]}[/bold]", expand=False)
            )

            if insights.get("key_insights"):
                console.print("\n[green]Key Insights:[/green]")
                for insight in insights["key_insights"]:
                    console.print(f"  - {insight[:100]}")

            if insights.get("action_items"):
                console.print("\n[yellow]Action Items:[/yellow]")
                for action in insights["action_items"]:
                    console.print(f"  - {action[:100]}")

            console.print(
                f"\n[cyan]Progress:[/cyan] {insights.get('progress_percent', 0):.1f}%"
            )
            console.print(
                "[cyan]Resources:[/cyan] "
                f"{insights.get('resources_consumed', 0)}/{insights.get('resources_total', 0)}"
            )
            console.print(
                f"[cyan]Days Remaining:[/cyan] {insights.get('days_remaining', 0)}"
            )

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
