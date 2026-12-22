# Database
import re
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


def _get_connect_args(database_url: str) -> dict:
    """Return connect args for the async database engine.

    Supabase requires SSL (sslmode=require) for all connections.
    Local development (localhost) does not need SSL.
    """
    if "localhost" in database_url or "127.0.0.1" in database_url:
        return {}
    # Remote databases (e.g., Supabase) require SSL
    return {"ssl": "require"}


engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    connect_args=_get_connect_args(settings.DATABASE_URL),
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

class Base(DeclarativeBase):
    pass

async def get_db() -> AsyncSession:
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
