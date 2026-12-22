from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from omnis.domain.tasks.etl import Pipe
from omnis.domain.tasks.task import Task

if TYPE_CHECKING:
    from omnis.ports import TaskRunner


@dataclass(frozen=True)
class Check(Task):
    """
    Fails if its pipe returns any row: each row is a problem found in the data, saying which row is
    wrong and why. It writes nothing, so the tasks the graph runs after it only run on data that
    passed it.
    """

    name: str
    pipe: Pipe
    runner: TaskRunner[Check] = field(kw_only=True, compare=False, repr=False)

    @property
    def doc(self) -> str:
        return (
            f"Check with pipe `{self.pipe.name}`: it fails if the pipe returns any row, one per problem.\n\n"
            f"```sql\n{self.pipe.query}\n```"
        )
