from typing import Literal

from pydantic import BaseModel, ConfigDict

from omnis.domain import Check
from omnis.ports import PipeRepository, TaskRunner, TaskType


class CheckDeclaration(BaseModel):
    """What the declaration of a check task says (`type: check`)."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["check"]
    pipe: str


class CheckTaskType(TaskType):
    """Check tasks (see CheckDeclaration): the pipe they name is looked up in the pipe repository."""

    name = "check"

    def __init__(self, pipe_repository: PipeRepository, runner: TaskRunner[Check]):
        self.pipe_repository = pipe_repository
        self.runner = runner

    def build(self, name: str, declaration: dict) -> Check:
        spec = CheckDeclaration.model_validate(declaration)
        pipe = self.pipe_repository.find(spec.pipe)
        if pipe is None:
            raise ValueError(f"Check '{name}': pipe '{spec.pipe}' not found")
        return Check(name=name, pipe=pipe, runner=self.runner)
