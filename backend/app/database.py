"""
Database setup — async SQLAlchemy with NullPool.

NullPool is required for Supabase's session pooler (pgbouncer).
pgbouncer manages its own connection pool; SQLAlchemy should not
pool on top of it. With NullPool every request opens and closes a
real connection through pgbouncer.

connect_args:
  statement_cache_size=0 and prepared_statement_cache_size=0 disable
  asyncpg's prepared statement cache. pgbouncer in session mode does
  not support prepared statements — leaving the cache on causes
  "prepared statement already exists" errors after the first request.

Note: pool_recycle and pool_pre_ping do not apply to NullPool and
are intentionally omitted.
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool
from app.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    poolclass=NullPool,
    connect_args={
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    },
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Create all tables on startup."""
    from app.models import db_models  # noqa: F401 — ensures models are registered
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)