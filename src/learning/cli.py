"""Compatibility facade for the split learning CLI modules."""

from src.learning.commands import (
    async_command,
    console,
    eval_cmd,
    goal,
    learn,
    learning,
    queue,
    register_learning_commands,
    source,
)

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


if __name__ == "__main__":
    learning()
