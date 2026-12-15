from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

# DATABASE_URL decides the backend: SQLite by default, PostgreSQL (asyncpg) when a
# postgresql+asyncpg:// URL is configured. Earlier versions silently replaced any
# PostgreSQL URL with SQLite, so docker-compose's Postgres was never used.
_db_url = make_url(settings.database_url)
_is_sqlite = _db_url.get_backend_name() == "sqlite"

if _is_sqlite and _db_url.database:
    Path(_db_url.database).parent.mkdir(parents=True, exist_ok=True)

engine = create_async_engine(
    _db_url,
    echo=settings.app_env == "development",
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
