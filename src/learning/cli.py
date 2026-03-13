"""
CLI Commands for ALP Learning Module

This module provides command-line interface commands:
- /goal <command> - Manage learning goals
- /source <command> - Manage approved sources
- /queue <command> - Manage resource queue
- /learn <command> - Learning operations
- /eval <command> - Run evaluations

The CLI integrates with the existing ALP CLI framework.

Usage:
    # Goals
    /goal add "Master DeFi yield strategies" --deadline 2024-03-15 --domains finance
    /goal list --status active
    /goal status <goal_id>
    /goal pause <goal_id>
    /goal resume <goal_id>

    # Sources
    /source add youtube --identifier "UCabcd123" --name "Finematics" --auto-learn
    /source list
    /source remove <source_id>

    # Queue
    /queue show
    /queue approve <resource_id>
    /queue reject <resource_id>
    /queue approve-all

    # Learning
    /learn status
    /learn insights <goal_id>

    # Evaluation
    /eval run <goal_id>
    /eval history <goal_id>
"""

import asyncio
import click
from datetime import datetime, timedelta
from typing import Optional, List
import logging

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm

console = Console()
logger = logging.getLogger(__name__)


def async_command(f):
    """Decorator to run async click commands."""

    def wrapper(*args, **kwargs):
        return asyncio.run(f(*args, **kwargs))

    return wrapper


@click.group()
@click.pass_context
def learning(ctx):
    """Autonomous learning commands."""
    ctx.ensure_object(dict)


# ==========================================
# GOAL COMMANDS
# ==========================================


@learning.group()
@click.pass_context
def goal(ctx):
    """Manage learning goals."""
    pass


@goal.command("add")
@click.argument("description")
@click.option("--deadline", "-d", help="Deadline (YYYY-MM-DD or 'in X days')")
@click.option(
    "--domains",
    "-D",
    multiple=True,
    type=click.Choice(["technology", "finance", "health", "business"]),
)
@click.option("--no-decompose", is_flag=True, help="Skip automatic goal decomposition")
@click.pass_context
@async_command
async def goal_add(
    ctx, description: str, deadline: str, domains: tuple, no_decompose: bool
):
    """Create a new learning goal.

    Example:
        /goal add "Master DeFi yield strategies" --deadline "2024-03-15" --domains finance
        /goal add "Learn Rust programming" -d "in 30 days" -D technology
    """
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine
    from src.learning.goal_decomposer import GoalDecomposer

    # Parse deadline
    if deadline.startswith("in "):
        days = int(deadline.split()[1])
        deadline_dt = datetime.utcnow() + timedelta(days=days)
    else:
        deadline_dt = datetime.strptime(deadline, "%Y-%m-%d")

    if not domains:
        domains = ["technology"]

    try:
        db = get_db_manager()
        async with db.session() as session:
            # Create decomposer (will use ChatEngine if available)
            decomposer = GoalDecomposer(chat_engine=None)

            engine = GoalEngine(session, decomposer=decomposer)

            goal = await engine.create_goal(
                description=description,
                deadline=deadline_dt,
                domains=list(domains),
                auto_decompose=not no_decompose,
            )

            console.print(f"[green]✓ Goal created successfully![/green]")
            console.print(f"  ID: {goal.id}")
            console.print(f"  Description: {goal.description}")
            console.print(f"  Deadline: {goal.deadline.strftime('%Y-%m-%d')}")
            console.print(f"  Domains: {', '.join(goal.domains)}")
            console.print(f"  Days remaining: {goal.days_remaining()}")

            if goal.decomposition:
                console.print(f"\n[cyan]Sub-topics:[/cyan]")
                for i, topic in enumerate(goal.decomposition.sub_topics[:5]):
                    console.print(f"  {i + 1}. {topic}")

                if len(goal.decomposition.sub_topics) > 5:
                    console.print(
                        f"  ... and {len(goal.decomposition.sub_topics) - 5} more"
                    )

    except Exception as e:
        console.print(f"[red]Error creating goal: {e}[/red]")


@goal.command("list")
@click.option(
    "--status", "-s", type=click.Choice(["active", "paused", "completed", "failed"])
)
@click.option("--limit", "-l", default=20)
@click.pass_context
@async_command
async def goal_list(ctx, status: Optional[str], limit: int):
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

            for g in goals:
                status_val = g.status.value if g.status else "unknown"
                color = status_colors.get(status_val, "white")

                table.add_row(
                    str(g.id)[:8],
                    f"[{color}]{status_val.upper()}[/{color}]",
                    g.description[:40] + "..."
                    if len(g.description) > 40
                    else g.description,
                    f"{float(g.progress_percent):.1f}%",
                    g.deadline.strftime("%Y-%m-%d") if g.deadline else "N/A",
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing goals: {e}[/red]")


@goal.command("status")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_status(ctx, goal_id: str):
    """Show detailed status of a goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            goal = await engine.get_goal(goal_id)

            if not goal:
                console.print(f"[red]Goal {goal_id} not found.[/red]")
                return

            # Main info
            console.print(
                Panel(
                    f"[bold]{goal.description}[/bold]",
                    title=f"Goal {goal.id[:8]}",
                    subtitle=f"Status: {goal.status.value if goal.status else 'unknown'}",
                )
            )

            info_table = Table(show_header=False)
            info_table.add_column("Key", style="cyan")
            info_table.add_column("Value")

            info_table.add_row("Status", goal.status.value if goal.status else "N/A")
            info_table.add_row("Domains", ", ".join(goal.domains or []))
            info_table.add_row("Progress", f"{float(goal.progress_percent):.1f}%")
            info_table.add_row(
                "Resources", f"{goal.resources_consumed}/{goal.resources_total}"
            )
            info_table.add_row(
                "Deadline",
                goal.deadline.strftime("%Y-%m-%d") if goal.deadline else "N/A",
            )
            info_table.add_row("Days Remaining", str(goal.days_remaining()))

            if goal.last_evaluation_score:
                color = "green" if goal.evaluation_passed else "red"
                info_table.add_row(
                    "Last Evaluation",
                    f"[{color}]{float(goal.last_evaluation_score):.1%}[/{color}]",
                )

            console.print(info_table)

            # Sub-topics
            if goal.decomposition and goal.decomposition.sub_topics:
                console.print("\n[cyan]Sub-topics:[/cyan]")
                for i, topic in enumerate(goal.decomposition.sub_topics):
                    console.print(f"  {i + 1}. {topic}")

            # Key insights
            if goal.key_insights:
                console.print("\n[green]Key Insights:[/green]")
                for insight in goal.key_insights[:5]:
                    console.print(f"  • {insight[:80]}...")

            # Action items
            if goal.action_items:
                console.print("\n[yellow]Action Items:[/yellow]")
                for action in goal.action_items[:5]:
                    console.print(f"  □ {action[:80]}...")

    except Exception as e:
        console.print(f"[red]Error getting goal status: {e}[/red]")


@goal.command("pause")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_pause(ctx, goal_id: str):
    """Pause a learning goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            result = await engine.pause_goal(goal_id)

            if result:
                console.print(f"[yellow]✓ Goal {goal_id} paused.[/yellow]")
            else:
                console.print(f"[red]Failed to pause goal {goal_id}.[/red]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@goal.command("resume")
@click.argument("goal_id")
@click.pass_context
@async_command
async def goal_resume(ctx, goal_id: str):
    """Resume a paused goal."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine

    try:
        db = get_db_manager()
        async with db.session() as session:
            engine = GoalEngine(session)
            result = await engine.resume_goal(goal_id)

            if result:
                console.print(f"[green]✓ Goal {goal_id} resumed.[/green]")
            else:
                console.print(f"[red]Failed to resume goal {goal_id}.[/red]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# ==========================================
# SOURCE COMMANDS
# ==========================================


@learning.group()
@click.pass_context
def source(ctx):
    """Manage approved sources."""
    pass


@source.command("add")
@click.argument(
    "source_type",
    type=click.Choice(
        [
            "arxiv_category",
            "arxiv_author",
            "youtube_channel",
            "youtube_playlist",
            "podcast_rss",
            "blog_rss",
            "web_domain",
            "manual_upload",
        ]
    ),
)
@click.option(
    "--identifier", "-i", required=True, help="Channel ID, RSS URL, or category"
)
@click.option("--name", "-n", required=True, help="Friendly name")
@click.option(
    "--auto-learn", is_flag=True, help="Auto-approve resources from this source"
)
@click.option(
    "--domains",
    "-D",
    multiple=True,
    type=click.Choice(["technology", "finance", "health", "business"]),
)
@click.option("--trust", "-t", type=float, default=0.8, help="Trust score (0-1)")
@click.pass_context
@async_command
async def source_add(
    ctx,
    source_type: str,
    identifier: str,
    name: str,
    auto_learn: bool,
    domains: tuple,
    trust: float,
):
    """Add an approved source for learning.

    Examples:
        /source add youtube_channel -i "UCabcd123" -n "Finematics" --auto-learn -D finance
        /source add arxiv_category -i "q-fin" -n "Quantitative Finance" -D finance
        /source add podcast_rss -i "https://podcast.example.com/feed" -n "AI Podcast"
    """
    from src.learning.database import get_db_manager
    from src.learning.source_manager import SourceManager
    from src.learning.models import SourceType

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = SourceManager(session)

            source = await manager.add_source(
                source_type=SourceType(source_type),
                identifier=identifier,
                name=name,
                auto_learn=auto_learn,
                domains=list(domains) if domains else None,
                trust_score=trust,
            )

            console.print(f"[green]✓ Source added successfully![/green]")
            console.print(f"  ID: {source.id}")
            console.print(f"  Type: {source_type}")
            console.print(f"  Name: {name}")
            console.print(f"  Auto-learn: {'Yes' if auto_learn else 'No'}")
            console.print(f"  Trust: {trust:.2f}")

    except Exception as e:
        console.print(f"[red]Error adding source: {e}[/red]")


@source.command("list")
@click.pass_context
@async_command
async def source_list(ctx):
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

            for s in sources:
                auto = "[green]Yes[/green]" if s.auto_learn else "[dim]No[/dim]"
                table.add_row(
                    str(s.id)[:8],
                    s.name[:25],
                    s.source_type.value if s.source_type else "N/A",
                    auto,
                    f"{float(s.trust_score):.2f}" if s.trust_score else "0.80",
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing sources: {e}[/red]")


@source.command("remove")
@click.argument("source_id")
@click.pass_context
@async_command
async def source_remove(ctx, source_id: str):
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
                console.print(f"[green]✓ Source {source_id} removed.[/green]")
            else:
                console.print(f"[red]Source {source_id} not found.[/red]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# ==========================================
# QUEUE COMMANDS
# ==========================================


@learning.group()
@click.pass_context
def queue(ctx):
    """Manage resource approval queue."""
    pass


@queue.command("show")
@click.option("--limit", "-l", default=20)
@click.option("--goal", "-g", help="Filter by goal ID")
@click.pass_context
@async_command
async def queue_show(ctx, limit: int, goal: Optional[str]):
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

            for r in resources:
                table.add_row(
                    str(r.id)[:8],
                    r.title[:40] + "..." if len(r.title) > 40 else r.title,
                    r.author_or_channel[:20] if r.author_or_channel else "N/A",
                    f"{float(r.relevance_score):.2f}" if r.relevance_score else "N/A",
                )

            console.print(table)

            console.print(f"\n[dim]Use /queue approve <id> or /queue reject <id>[/dim]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@queue.command("approve")
@click.argument("resource_id")
@click.pass_context
@async_command
async def queue_approve(ctx, resource_id: str):
    """Approve a resource for learning."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            result = await manager.approve_resource(resource_id)

            if result:
                console.print(f"[green]✓ Resource {resource_id} approved.[/green]")
            else:
                console.print(f"[red]Failed to approve resource {resource_id}.[/red]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@queue.command("reject")
@click.argument("resource_id")
@click.pass_context
@async_command
async def queue_reject(ctx, resource_id: str):
    """Reject a resource."""
    from src.learning.database import get_db_manager
    from src.learning.queue_manager import QueueManager

    try:
        db = get_db_manager()
        async with db.session() as session:
            manager = QueueManager(session)
            result = await manager.reject_resource(resource_id)

            if result:
                console.print(f"[yellow]✓ Resource {resource_id} rejected.[/yellow]")
            else:
                console.print(f"[red]Failed to reject resource {resource_id}.[/red]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@queue.command("approve-all")
@click.option("--goal", "-g", help="Only approve resources for this goal")
@click.option("--min-relevance", type=float, help="Minimum relevance score")
@click.pass_context
@async_command
async def queue_approve_all(ctx, goal: Optional[str], min_relevance: Optional[float]):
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

            console.print(f"[green]✓ Approved {count} resources.[/green]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# ==========================================
# LEARN COMMANDS
# ==========================================


@learning.group()
@click.pass_context
def learn(ctx):
    """Learning status and insights."""
    pass


@learn.command("status")
@click.pass_context
@async_command
async def learn_status(ctx):
    """Show current learning status."""
    from src.learning.database import get_db_manager
    from src.learning.goal_engine import GoalEngine
    from src.learning.queue_manager import QueueManager
    from src.learning.learning_processor import LearningProcessor

    try:
        db = get_db_manager()
        async with db.session() as session:
            goal_engine = GoalEngine(session)
            queue_manager = QueueManager(session)
            processor = LearningProcessor(session)

            # Get statistics
            goal_stats = await goal_engine.get_statistics()
            queue_stats = await queue_manager.get_queue_statistics()
            processing_stats = await processor.get_processing_statistics()

            console.print(Panel("[bold]Learning Status[/bold]", expand=False))

            # Goals
            console.print("\n[cyan]Goals:[/cyan]")
            console.print(f"  Active: {goal_stats.get('active', 0)}")
            console.print(f"  Paused: {goal_stats.get('paused', 0)}")
            console.print(f"  Completed: {goal_stats.get('completed', 0)}")
            console.print(f"  Failed: {goal_stats.get('failed', 0)}")

            # Queue
            console.print("\n[cyan]Queue:[/cyan]")
            console.print(f"  Pending: {queue_stats.get('pending_approval', 0)}")
            console.print(
                f"  Approved: {queue_stats.get('by_status', {}).get('approved', 0)}"
            )
            console.print(
                f"  Auto-approved: {queue_stats.get('by_status', {}).get('auto_approved', 0)}"
            )

            # Processing
            console.print("\n[cyan]Processing:[/cyan]")
            console.print(
                f"  Queued: {processing_stats.get('by_status', {}).get('queued', 0)}"
            )
            console.print(
                f"  Processing: {processing_stats.get('by_status', {}).get('processing', 0)}"
            )
            console.print(
                f"  Completed: {processing_stats.get('by_status', {}).get('completed', 0)}"
            )
            console.print(
                f"  Failed: {processing_stats.get('by_status', {}).get('failed', 0)}"
            )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@learn.command("insights")
@click.argument("goal_id")
@click.option("--limit", "-l", default=10)
@click.pass_context
@async_command
async def learn_insights(ctx, goal_id: str, limit: int):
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

            # Key insights
            if insights.get("key_insights"):
                console.print("\n[green]Key Insights:[/green]")
                for insight in insights["key_insights"]:
                    console.print(f"  • {insight[:100]}")

            # Action items
            if insights.get("action_items"):
                console.print("\n[yellow]Action Items:[/yellow]")
                for action in insights["action_items"]:
                    console.print(f"  □ {action[:100]}")

            # Progress
            console.print(
                f"\n[cyan]Progress:[/cyan] {insights.get('progress_percent', 0):.1f}%"
            )
            console.print(
                f"[cyan]Resources:[/cyan] {insights.get('resources_consumed', 0)}/{insights.get('resources_total', 0)}"
            )
            console.print(
                f"[cyan]Days Remaining:[/cyan] {insights.get('days_remaining', 0)}"
            )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# ==========================================
# EVALUATION COMMANDS
# ==========================================


@learning.group()
@click.pass_context
def eval_cmd(ctx):
    """Evaluation commands."""
    pass


@eval_cmd.command("run")
@click.argument("goal_id")
@click.option("--questions", "-q", default=10, help="Number of questions")
@click.pass_context
@async_command
async def eval_run(ctx, goal_id: str, questions: int):
    """Run evaluation for a goal."""
    from src.learning.database import get_db_manager
    from src.learning.evaluator import LearningEvaluator

    try:
        db = get_db_manager()
        async with db.session() as session:
            evaluator = LearningEvaluator(session)

            console.print(
                f"[cyan]Creating evaluation session for goal {goal_id}...[/cyan]"
            )

            eval_session = await evaluator.create_evaluation_session(
                goal_id=goal_id,
                num_questions=questions,
            )

            console.print(f"[cyan]Running evaluation ({questions} questions)...[/cyan]")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Evaluating...", total=None)
                result = await evaluator.run_evaluation(eval_session)

            # Display results
            console.print(Panel("[bold]Evaluation Results[/bold]", expand=False))

            console.print(f"\n[bold]Overall Score:[/bold] {result.overall_score:.1%}")
            console.print(f"  Recall: {result.recall_score:.1%}")
            console.print(f"  Comprehension: {result.comprehension_score:.1%}")
            console.print(f"  Application: {result.application_score:.1%}")

            if result.passed:
                console.print(
                    f"\n[green bold]✓ PASSED[/green bold] (threshold: {evaluator.pass_threshold:.0%})"
                )
            else:
                console.print(
                    f"\n[red bold]✗ NOT PASSED[/red bold] (threshold: {evaluator.pass_threshold:.0%})"
                )

    except Exception as e:
        console.print(f"[red]Error running evaluation: {e}[/red]")


@eval_cmd.command("history")
@click.argument("goal_id")
@click.option("--limit", "-l", default=5)
@click.pass_context
@async_command
async def eval_history(ctx, goal_id: str, limit: int):
    """Show evaluation history for a goal."""
    from src.learning.database import get_db_manager
    from src.learning.evaluator import LearningEvaluator

    try:
        db = get_db_manager()
        async with db.session() as session:
            evaluator = LearningEvaluator(session)
            history = await evaluator.get_evaluation_history(goal_id, limit=limit)

            if not history:
                console.print(
                    f"[yellow]No evaluation history for goal {goal_id}.[/yellow]"
                )
                return

            table = Table(title=f"Evaluation History for Goal {goal_id[:8]}")
            table.add_column("Date", width=12)
            table.add_column("Score", width=10)
            table.add_column("Recall", width=10)
            table.add_column("Comp.", width=10)
            table.add_column("Appl.", width=10)
            table.add_column("Result", width=10)

            for e in history:
                passed_color = "green" if e.passed else "red"
                table.add_row(
                    e.created_at.strftime("%Y-%m-%d") if e.created_at else "N/A",
                    f"{float(e.overall_score):.1%}" if e.overall_score else "N/A",
                    f"{float(e.recall_score):.1%}" if e.recall_score else "N/A",
                    f"{float(e.comprehension_score):.1%}"
                    if e.comprehension_score
                    else "N/A",
                    f"{float(e.application_score):.1%}"
                    if e.application_score
                    else "N/A",
                    f"[{passed_color}]{'PASS' if e.passed else 'FAIL'}[/{passed_color}]",
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# ==========================================
# REGISTER WITH MAIN CLI
# ==========================================


def register_learning_commands(main_cli):
    """Register learning commands with main ALP CLI."""
    main_cli.add_command(learning, name="learning")

    # Also add shorthand aliases
    main_cli.add_command(goal, name="goal")
    main_cli.add_command(source, name="source")
    main_cli.add_command(queue, name="queue")
    main_cli.add_command(learn, name="learn")
    main_cli.add_command(eval_cmd, name="eval")


# For standalone usage
if __name__ == "__main__":
    learning()
