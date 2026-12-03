import asyncpg
import httpx
import pytest_asyncio
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings

# bcrypt at full cost makes every seeded test slow; weaken it for tests only.
settings.bcrypt_rounds = 4

from app.core.database import Base, get_db  # noqa: E402
from app.core.seed import seed_all  # noqa: E402
from app.main import app  # noqa: E402

_test_db_ready = False


async def _ensure_test_database() -> None:
    global _test_db_ready
    if _test_db_ready:
        return
    url = make_url(settings.test_database_url)
    admin_dsn = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    conn = await asyncpg.connect(admin_dsn)
    try:
        exists = await conn.fetchval("select 1 from pg_database where datname = $1", url.database)
        if not exists:
            await conn.execute(f'create database "{url.database}"')
    finally:
        await conn.close()
    _test_db_ready = True


@pytest_asyncio.fixture
async def session_factory():
    await _ensure_test_database()
    engine = create_async_engine(settings.test_database_url, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with factory() as db:
        await seed_all(db)
    yield factory
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(session_factory):
    async def override_get_db():
        async with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def login(client, email, password):
    return await client.post("/auth/login", json={"email": email, "password": password})


async def auth_headers(client, email, password):
    token = (await login(client, email, password)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


ADMIN = ("admin1@example.com", "admin123")
EMPLOYEE = ("alice@example.com", "employee123")
