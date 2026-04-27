"""Evaluation commands for the learning CLI."""

import click
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from src.learning.commands.shared import async_command, console, learning


@learning.group()
@click.pass_context
def eval_cmd(ctx: click.Context) -> None:
    """Evaluation commands."""


@eval_cmd.command("run")
@click.argument("goal_id")
@click.option("--questions", "-q", default=10, help="Number of questions")
@click.pass_context
@async_command
async def eval_run(ctx: click.Context, goal_id: str, questions: int) -> None:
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
                progress.add_task("Evaluating...", total=None)
                result = await evaluator.run_evaluation(eval_session)

            console.print(Panel("[bold]Evaluation Results[/bold]", expand=False))
            console.print(f"\n[bold]Overall Score:[/bold] {result.overall_score:.1%}")
            console.print(f"  Recall: {result.recall_score:.1%}")
            console.print(f"  Comprehension: {result.comprehension_score:.1%}")
            console.print(f"  Application: {result.application_score:.1%}")

            if result.passed:
                console.print(
                    "\n[green bold]PASSED[/green bold] "
                    f"(threshold: {evaluator.pass_threshold:.0%})"
                )
            else:
                console.print(
                    "\n[red bold]NOT PASSED[/red bold] "
                    f"(threshold: {evaluator.pass_threshold:.0%})"
                )

    except Exception as exc:
        console.print(f"[red]Error running evaluation: {exc}[/red]")


@eval_cmd.command("history")
@click.argument("goal_id")
@click.option("--limit", "-l", default=5)
@click.pass_context
@async_command
async def eval_history(ctx: click.Context, goal_id: str, limit: int) -> None:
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

            for entry in history:
                passed_color = "green" if entry.passed else "red"
                table.add_row(
                    entry.created_at.strftime("%Y-%m-%d") if entry.created_at else "N/A",
                    f"{float(entry.overall_score):.1%}" if entry.overall_score else "N/A",
                    f"{float(entry.recall_score):.1%}" if entry.recall_score else "N/A",
                    f"{float(entry.comprehension_score):.1%}"
                    if entry.comprehension_score
                    else "N/A",
                    f"{float(entry.application_score):.1%}"
                    if entry.application_score
                    else "N/A",
                    f"[{passed_color}]{'PASS' if entry.passed else 'FAIL'}[/{passed_color}]",
                )

            console.print(table)

    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
