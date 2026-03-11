import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — registers all models with Base.metadata
from app.main import app
from app.db.base import Base
from app.db.session import get_db

TEST_DATABASE_URL = "postgresql+asyncpg://taskflow:taskflow@localhost:5432/taskflow_test"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def setup_test_db():
    """Create all tables once per test session, drop on teardown."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture(loop_scope="session")
async def db_session():
    """Yields a session that is rolled back after each test (isolation)."""
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(loop_scope="session")
async def client(db_session: AsyncSession):
    """HTTP test client with:
    - DB overridden to the rolled-back test session
    - Redis pub/sub and APScheduler mocked out (no external services needed)
    """
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with (
        # Suppress the Redis subscriber background task
        patch("app.api.v1.ws.start_redis_subscriber", new_callable=AsyncMock),
        # Suppress APScheduler startup
        patch("app.tasks.scheduler.setup_scheduler"),
        patch("app.tasks.scheduler.scheduler"),
        # Make event publishing a no-op (Redis not available in unit tests)
        patch("app.core.events.publish_board_event", new_callable=AsyncMock),
        # Make activity logging a no-op (uses separate DB session which would
        # escape the rolled-back transaction)
        patch("app.services.activity.log_and_broadcast", new_callable=AsyncMock),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac

    app.dependency_overrides.clear()
