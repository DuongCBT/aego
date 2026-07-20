import uuid

from sqlalchemy import delete, func, insert, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.user import Permission, Role, User
from domain.repositories.user_repository import UserRepository
from domain.value_objects.enums import UserStatus
from infrastructure.database.postgres.models.user import UserModel, user_roles


class PostgresUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(UserModel).where(UserModel.id == user_id, UserModel.deleted_at.is_(None))
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(model) if model else None

    async def get_by_username(self, workspace_id: uuid.UUID, username: str) -> User | None:
        stmt = select(UserModel).where(
            UserModel.workspace_id == workspace_id,
            UserModel.username == username,
            UserModel.deleted_at.is_(None),
        )
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(UserModel).where(UserModel.email == email, UserModel.deleted_at.is_(None))
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(model) if model else None

    async def add(self, user: User) -> None:
        model = UserModel(
            id=user.id,
            workspace_id=user.workspace_id,
            department_id=user.department_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            password_hash=user.password_hash,
            status=user.status.value,
            last_login=user.last_login,
        )
        self._session.add(model)
        await self._session.flush()

    async def update(self, user: User) -> None:
        model = await self._session.get(UserModel, user.id)
        if model is None:
            return
        model.username = user.username
        model.email = user.email
        model.full_name = user.full_name
        model.password_hash = user.password_hash
        model.status = user.status.value
        model.last_login = user.last_login
        model.department_id = user.department_id
        model.deleted_at = user.deleted_at
        await self._session.flush()

    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        search: str | None = None,
        status: UserStatus | None = None,
        department_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[User], int]:
        conditions = [UserModel.workspace_id == workspace_id, UserModel.deleted_at.is_(None)]
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(
                    UserModel.full_name.ilike(like),
                    UserModel.username.ilike(like),
                    UserModel.email.ilike(like),
                )
            )
        if status is not None:
            conditions.append(UserModel.status == status.value)
        if department_id is not None:
            conditions.append(UserModel.department_id == department_id)

        count_stmt = select(func.count()).select_from(UserModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(UserModel)
            .where(*conditions)
            .order_by(UserModel.created_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def assign_role(
        self, user_id: uuid.UUID, role_id: uuid.UUID, assigned_by: uuid.UUID
    ) -> None:
        exists_stmt = select(user_roles.c.user_id).where(
            user_roles.c.user_id == user_id, user_roles.c.role_id == role_id
        )
        if (await self._session.execute(exists_stmt)).first() is not None:
            return
        await self._session.execute(
            insert(user_roles).values(user_id=user_id, role_id=role_id, created_by=assigned_by)
        )
        await self._session.flush()

    async def remove_role(self, user_id: uuid.UUID, role_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(user_roles).where(
                user_roles.c.user_id == user_id, user_roles.c.role_id == role_id
            )
        )
        await self._session.flush()


def _to_entity(model: UserModel) -> User:
    return User(
        id=model.id,
        workspace_id=model.workspace_id,
        username=model.username,
        email=model.email,
        full_name=model.full_name,
        password_hash=model.password_hash,
        status=UserStatus(model.status),
        created_at=model.created_at,
        updated_at=model.updated_at,
        roles=[
            Role(
                id=role.id,
                name=role.name,
                description=role.description,
                permissions=[
                    Permission(id=permission.id, code=permission.code, description=permission.description)
                    for permission in role.permissions
                ],
            )
            for role in model.roles
        ],
        last_login=model.last_login,
        department_id=model.department_id,
        deleted_at=model.deleted_at,
    )
