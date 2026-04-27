"""Registration helpers for the split learning CLI."""

from src.learning.commands.evaluation import eval_cmd
from src.learning.commands.goals import goal
from src.learning.commands.learn import learn
from src.learning.commands.queue import queue
from src.learning.commands.shared import learning
from src.learning.commands.sources import source


def register_learning_commands(main_cli: object) -> None:
    """Register learning commands with the main ALP CLI."""
    main_cli.add_command(learning, name="learning")
    main_cli.add_command(goal, name="goal")
    main_cli.add_command(source, name="source")
    main_cli.add_command(queue, name="queue")
    main_cli.add_command(learn, name="learn")
    main_cli.add_command(eval_cmd, name="eval")
