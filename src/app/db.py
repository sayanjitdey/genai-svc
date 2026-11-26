from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings


# Lazy on purpose: importing app.db must not read settings or build an engine.
# An import-time engine freezes DATABASE_URL before tests can override it and
# makes `import app.db` fail when env is absent. create_async_engine opens no
# connection until first use, so this only defers config resolution.
@lru_cache
def get_engine() -> AsyncEngine:
    return create_async_engine(get_settings().database_url, pool_pre_ping=True)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False keeps attributes loadable after commit, which an
    # async session can't do (it can't lazily refresh outside an await).
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session
