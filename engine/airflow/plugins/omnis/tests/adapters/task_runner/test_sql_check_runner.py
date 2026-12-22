"""
Checks on PostgreSQL. Every test starts from the table orig.t, whose rows the pipes look for problems in.
"""
import pytest
from psycopg2 import errors

from omnis.adapters import PostgresDatabase, SqlCheckRunner
from omnis.domain import Check, Pipe
from omnis.tests.fakes import RUN_CONTEXT

pytestmark = pytest.mark.integration

# One row per problem: the rows of orig.t without categoria
PIPE = "SELECT 'D1' AS diagnostico, id, categoria FROM orig.t WHERE categoria IS NULL ORDER BY id"


@pytest.fixture
def postgres(postgres):
    postgres.execute(
        "CREATE SCHEMA orig; CREATE TABLE orig.t (id INTEGER, categoria TEXT);"
        "INSERT INTO orig.t VALUES (1, 'Ocio'), (2, 'Vivienda');"
    )
    return postgres


def run(postgres, query: str) -> int:
    check = Check("check.t", pipe=Pipe("check.t", query), runner=SqlCheckRunner(PostgresDatabase(postgres.dsn)))
    return check.runner.run(check, RUN_CONTEXT)


def test_passes_when_the_pipe_returns_no_row(postgres):
    """
    Checks: a check whose pipe returns no row passes, and says it did nothing (0).

    If it fails: a check would fail on data without problems, so every run would stop at it and
    nothing after it in the graph would ever run.
    """
    assert run(postgres, PIPE) == 0


def test_fails_with_every_problem_the_pipe_returns(postgres):
    """
    Checks: a check whose pipe returns rows fails with the check and pipe names, how many problems
    there are, the pipe's columns and each row, with NULL written as NULL.

    If it fails: a run with wrong data would go on as if it were right, or would stop without saying
    which rows are wrong, so whoever reads the failure couldn't fix the data from it.
    """
    postgres.execute("INSERT INTO orig.t VALUES (3, NULL), (4, NULL)")

    with pytest.raises(ValueError) as failure:
        run(postgres, PIPE)

    assert str(failure.value) == (
        "Check 'check.t': pipe 'check.t' found 2 problems (diagnostico | id | categoria):\n"
        "D1 | 3 | NULL\n"
        "D1 | 4 | NULL"
    )


def test_lists_only_the_first_problems_and_says_how_many_more(postgres):
    """
    Checks: with more problems than SqlCheckRunner.MAX_SHOWN, the error lists the first MAX_SHOWN in
    the order of the pipe, counts them all, and says how many it left out.

    If it fails: a pipe that finds thousands of problems (a column wrong in every row) would put all
    of them in the error, which Airflow and the failure e-mail would show as one huge message; or the
    count would be wrong, so the size of the problem would be unknown.
    """
    postgres.execute("INSERT INTO orig.t SELECT id, NULL FROM generate_series(101, 160) AS id")

    with pytest.raises(ValueError) as failure:
        run(postgres, PIPE)

    message = str(failure.value)
    lines = message.splitlines()
    assert "found 60 problems" in lines[0]
    assert lines[1] == "D1 | 101 | NULL"
    assert lines[SqlCheckRunner.MAX_SHOWN] == f"D1 | {100 + SqlCheckRunner.MAX_SHOWN} | NULL"
    assert lines[-1] == f"... and {60 - SqlCheckRunner.MAX_SHOWN} more"
    assert len(lines) == SqlCheckRunner.MAX_SHOWN + 2


def test_a_pipe_that_writes_fails_and_changes_nothing(postgres):
    """
    Checks: a pipe that calls a function that deletes rows fails because the check runs in a
    read-only transaction, and the rows are still there. A SELECT can only write through a
    function like this one.

    If it fails: a check could change the data it is meant to only look at, and commit the change
    when it passes.
    """
    postgres.execute(
        "CREATE FUNCTION orig.empty_t() RETURNS INTEGER LANGUAGE plpgsql AS $$"
        " BEGIN DELETE FROM orig.t; RETURN 0; END $$"
    )

    with pytest.raises(errors.ReadOnlySqlTransaction):
        run(postgres, "SELECT orig.empty_t() AS emptied")

    assert postgres.fetch("SELECT id FROM orig.t ORDER BY id") == [(1,), (2,)]
