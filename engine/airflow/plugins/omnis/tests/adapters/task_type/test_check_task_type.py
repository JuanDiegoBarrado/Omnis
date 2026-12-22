import pytest
from pydantic import ValidationError

from omnis.adapters import CheckTaskType, SqlPipeParser
from omnis.domain import Check, Pipe
from omnis.ports import PipeRepository
from omnis.tests.fakes import FakeRunner, InMemoryFiles

PIPES = InMemoryFiles({"artifacts/pipes/check.t.sql": b"SELECT 'D1' AS diagnostico FROM orig.t WHERE a IS NULL"})


def make_task_type(runner=None) -> CheckTaskType:
    return CheckTaskType(pipe_repository=PipeRepository(PIPES, SqlPipeParser()), runner=runner or FakeRunner())


def test_builds_the_check_with_its_pipe_and_runner():
    """
    Checks: a `check` declaration becomes a Check with the pipe it names (read from
    artifacts/pipes/) and the runner the flow injected.

    If it fails: checks would be built with the wrong query, so they would look for other problems
    than those written in their pipe, or would run on another runner than the one wired.
    """
    runner = FakeRunner()

    check = make_task_type(runner).build("check.t", {"type": "check", "pipe": "check.t"})

    assert check == Check(
        "check.t", pipe=Pipe("check.t", "SELECT 'D1' AS diagnostico FROM orig.t WHERE a IS NULL"), runner=runner
    )
    assert check.runner is runner


def test_a_pipe_that_does_not_exist_fails():
    """
    Checks: a check whose `pipe` names a file not in artifacts/pipes/ is rejected, naming the pipe.

    If it fails: a misspelled or deleted pipe would be found out only when the check runs, or the
    check would be built without a query.
    """
    with pytest.raises(ValueError, match="pipe 'missing' not found"):
        make_task_type().build("check.t", {"type": "check", "pipe": "missing"})


@pytest.mark.parametrize("declaration", [
    {"type": "check"},
    {"type": "check", "pipe": "check.t", "destination": "check.t"},
    {"type": "check", "pipe": "check.t", "strategy": "merge"},
])
def test_an_invalid_declaration_fails(declaration):
    """
    Checks: a check declaration without `pipe`, or with a key of an ETL (destination, strategy), is
    rejected.

    If it fails: a check declared as if it wrote a table would be accepted and silently write
    nothing, so whoever wrote it would expect a table that never fills.
    """
    with pytest.raises(ValidationError):
        make_task_type().build("check.t", declaration)
