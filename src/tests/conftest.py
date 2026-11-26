"""Shared test fixtures.

Database strategy: real Postgres, one throwaway schema per test run, and each
test wrapped in an outer transaction that is rolled back.

Why not aiosqlite? It is fast, but it hides exactly the bugs this app can have:
  * timestamptz: SQLite has no tz-aware type; DateTime(timezone=True) round-trips
    naive datetimes, so tz bugs pass locally and fail in prod.
  * server_default=func.now(): SQLite compiles it to CURRENT_TIMESTAMP (UTC text),
    Postgres to now() (transaction start, timestamptz). Different type and semantics.
  * concurrency/locking: SQLite serializes writers with a file lock; Postgres has
    row locks, MVCC and isolation levels. Races and deadlocks never show up.
  * dialect: asyncpg-specific errors, type coercion (e.g. int vs str ids), JSONB,
    ON CONFLICT, etc. A green SQLite suite proves little about the real driver.

Trade-off: needs a running Postgres (TEST_DATABASE_URL). Rollback-per-test also
means code that opens its own connection/transaction can't see test data; those
tests should use a committed fixture instead.
"""

import os
import uuid
from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import Settings, get_settings
from app.db import get_session
from app.main import create_app
from app.models import Base
from app.security import create_access_token

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/genai_test",
)
TEST_JWT_SECRET = "test-secret-0123456789abcdef0123456789abcdef"  # 44 chars, > 32


@pytest.fixture(autouse=True)
def _clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # create_app() calls get_settings() directly (not via Depends), so pin the
    # env too; real env vars beat .env, keeping tests off the dev config.
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="local",
        database_url=TEST_DATABASE_URL,
        jwt_secret=TEST_JWT_SECRET,  # pyright: ignore[reportArgumentType]
        _env_file=None,  # type: ignore[call-arg]  # never read the dev .env
    )


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def db_engine() -> AsyncIterator[AsyncEngine]:
    schema = f"test_{uuid.uuid4().hex[:12]}"
    admin = create_async_engine(TEST_DATABASE_URL, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"server_settings": {"search_path": schema}},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()
        async with admin.connect() as conn:
            await conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        await admin.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    conn: AsyncConnection = await db_engine.connect()
    outer = await conn.begin()
    # create_savepoint: the app's session.commit() only releases a SAVEPOINT,
    # so the outer transaction still rolls everything back.
    session = async_sessionmaker(
        bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )()
    try:
        yield session
    finally:
        await session.close()
        await outer.rollback()
        await conn.close()


@pytest_asyncio.fixture
async def client(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_session] = lambda: db_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.fixture
def auth_headers(settings: Settings) -> dict[str, str]:
    token = create_access_token("test-user", settings)
    return {"Authorization": f"Bearer {token}"}
