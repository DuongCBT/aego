from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.postgres.session import get_db_session


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db_session():
        yield session
