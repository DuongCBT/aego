import uuid
from abc import ABC, abstractmethod

from domain.entities.workspace import Workspace


class WorkspaceRepository(ABC):
    @abstractmethod
    async def get_by_id(self, workspace_id: uuid.UUID) -> Workspace | None: ...

    @abstractmethod
    async def get_by_name(self, name: str) -> Workspace | None: ...

    @abstractmethod
    async def add(self, workspace: Workspace) -> None: ...

    @abstractmethod
    async def update(self, workspace: Workspace) -> None: ...
