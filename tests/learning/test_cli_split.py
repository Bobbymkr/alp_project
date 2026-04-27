import click

from src.learning.cli import (
    eval_cmd,
    goal,
    learn,
    learning,
    queue,
    register_learning_commands,
    source,
)


def test_learning_group_keeps_expected_subcommands() -> None:
    assert set(learning.commands) == {
        goal.name,
        source.name,
        queue.name,
        learn.name,
        eval_cmd.name,
    }


def test_command_groups_keep_expected_commands() -> None:
    assert set(goal.commands) == {"add", "list", "status", "pause", "resume"}
    assert set(source.commands) == {"add", "list", "remove"}
    assert set(queue.commands) == {"show", "approve", "reject", "approve-all"}
    assert set(learn.commands) == {"status", "insights"}
    assert set(eval_cmd.commands) == {"run", "history"}


def test_register_learning_commands_preserves_aliases() -> None:
    @click.group()
    def root() -> None:
        pass

    register_learning_commands(root)

    assert set(root.commands) == {"learning", "goal", "source", "queue", "learn", "eval"}
    assert root.commands["learning"] is learning
    assert root.commands["goal"] is goal
    assert root.commands["source"] is source
    assert root.commands["queue"] is queue
    assert root.commands["learn"] is learn
    assert root.commands["eval"] is eval_cmd
