import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.workspace import Workspace
from domain.repositories.workspace_repository import WorkspaceRepository
from domain.value_objects.enums import WorkspaceStatus
from infrastructure.database.postgres.models.workspace import WorkspaceModel


class PostgresWorkspaceRepository(WorkspaceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, workspace_id: uuid.UUID) -> Workspace | None:
        model = await self._session.get(WorkspaceModel, workspace_id)
        return _to_entity(model) if model else None

    async def get_by_name(self, name: str) -> Workspace | None:
        result = await self._session.execute(
            select(WorkspaceModel).where(WorkspaceModel.name == name)
        )
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def add(self, workspace: Workspace) -> None:
        self._session.add(
            WorkspaceModel(
                id=workspace.id,
                name=workspace.name,
                description=workspace.description,
                status=workspace.status.value,
                settings=workspace.settings,
            )
        )
        await self._session.flush()

    async def update(self, workspace: Workspace) -> None:
        model = await self._session.get(WorkspaceModel, workspace.id)
        if model is None:
            return
        model.name = workspace.name
        model.description = workspace.description
        model.status = workspace.status.value
        model.settings = workspace.settings
        await self._session.flush()


def _to_entity(model: WorkspaceModel) -> Workspace:
    return Workspace(
        id=model.id,
        name=model.name,
        description=model.description,
        status=WorkspaceStatus(model.status),
        created_at=model.created_at,
        updated_at=model.updated_at,
        settings=model.settings or {},
    )
