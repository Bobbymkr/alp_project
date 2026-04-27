"""Split command modules for the learning CLI."""

from src.learning.commands.evaluation import eval_cmd
from src.learning.commands.goals import goal
from src.learning.commands.learn import learn
from src.learning.commands.main import register_learning_commands
from src.learning.commands.queue import queue
from src.learning.commands.shared import async_command, console, learning
from src.learning.commands.sources import source

__all__ = [
    "async_command",
    "console",
    "eval_cmd",
    "goal",
    "learn",
    "learning",
    "queue",
    "register_learning_commands",
    "source",
]
