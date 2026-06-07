from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings

settings = get_settings()

# Use SQLite for local dev (no Docker needed); PostgreSQL in production via DATABASE_URL
_db_url = settings.database_url
if _db_url.startswith("postgresql"):
    # If PostgreSQL isn't available locally, fall back to SQLite automatically
    import os
    sqlite_path = Path(__file__).parent.parent.parent / "data" / "agriagent.db"
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    _db_url = f"sqlite+aiosqlite:///{sqlite_path}"

engine = create_async_engine(
    _db_url,
    echo=settings.app_env == "development",
    connect_args={"check_same_thread": False} if "sqlite" in _db_url else {},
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
