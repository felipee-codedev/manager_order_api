from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from order_manager_api.core.settings import Settings

engine = create_async_engine(Settings().DATABASE_URL)

async def get_session() :
    async with AsyncSession(engine) as session:
        yield session
