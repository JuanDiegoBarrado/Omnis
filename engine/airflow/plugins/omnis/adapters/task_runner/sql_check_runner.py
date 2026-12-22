from omnis.domain import Check, RunContext
from omnis.ports import Database, TaskRunner


class SqlCheckRunner(TaskRunner[Check]):
    """
    Runs checks on a relational database (PostgreSQL syntax).

    The pipe of a check is a SELECT, embedded as a subquery, that returns one row per problem. If it
    returns none, the check passes. If it returns any, the check fails with how many there are and
    the first MAX_SHOWN of them, in the order the pipe returns them, one per line with its values
    separated by " | " (NULL as NULL). The error is what Airflow shows in the log of the task.

    It runs in a read-only transaction, so a pipe that would write (calling a function that
    deletes, say) fails instead of changing the data it checks; and since it writes nothing, it
    signs nothing.
    """

    # The problems listed in the error at most; the error also says how many there are in all
    MAX_SHOWN = 50

    def __init__(self, database: Database):
        self._database = database

    def run(self, task: Check, context: RunContext) -> int:
        check = task
        with self._database as db:
            db.execute_sql("SET TRANSACTION READ ONLY")
            rows, columns = db.fetch_all_with_columns(
                f"SELECT * FROM (\n{check.pipe.query}\n) AS pipe LIMIT {self.MAX_SHOWN + 1}"
            )
            if not rows:
                return 0
            total = len(rows)
            if total > self.MAX_SHOWN:
                total = db.fetch_all(f"SELECT COUNT(*) FROM (\n{check.pipe.query}\n) AS pipe")[0][0]

        shown = rows[: self.MAX_SHOWN]
        lines = [" | ".join("NULL" if value is None else str(value) for value in row) for row in shown]
        more = f"\n... and {total - len(shown)} more" if total > len(shown) else ""
        raise ValueError(
            f"Check '{check.name}': pipe '{check.pipe.name}' found {total} problem{'s' if total != 1 else ''}"
            f" ({' | '.join(columns)}):\n" + "\n".join(lines) + more
        )
