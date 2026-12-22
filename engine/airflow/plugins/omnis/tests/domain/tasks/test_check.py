from omnis.domain import Check, Pipe
from omnis.tests.fakes import FakeRunner

PIPE = Pipe("check.t", "SELECT 'D1' AS diagnostico, 'wrong' AS detalle WHERE false")


def test_writes_and_creates_no_table():
    """
    Checks: a check writes no table and creates none.

    If it fails: Flow's checks would count the check as a writer, so a flow could reject it for
    writing a table without DDL, or reject the ETL that really writes that table for sharing it.
    """
    check = Check("check.t", pipe=PIPE, runner=FakeRunner())

    assert check.writes == ()
    assert check.creates == ()


def test_its_doc_shows_its_pipe():
    """
    Checks: the doc of a check names its pipe and shows its query.

    If it fails: Airflow would show the check without the query that decides what is a problem, so
    whoever reads a failure there couldn't see what was checked without opening the flow's files.
    """
    doc = Check("check.t", pipe=PIPE, runner=FakeRunner()).doc

    assert "`check.t`" in doc
    assert PIPE.query in doc
