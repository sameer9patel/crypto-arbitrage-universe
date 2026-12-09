"""
Asynchronous Database Setup
Provides async session management compatible with PostgreSQL and SQLite.
"""

from typing import AsyncGenerator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings
from app.core.models import Base
from app.core.logging_config import logger

# Create async engine with SQLite WAL & timeout configuration
connect_args = {"timeout": 30.0} if "sqlite" in settings.DATABASE_URL.lower() else {}
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,
    connect_args=connect_args
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def init_db():
    """Create tables if they don't exist (or run TimescaleDB hypertable setups)"""
    try:
        async with engine.begin() as conn:
            if "sqlite" in settings.DATABASE_URL.lower():
                await conn.execute(text("PRAGMA journal_mode=WAL;"))
                await conn.execute(text("PRAGMA busy_timeout=15000;"))

            await conn.run_sync(Base.metadata.create_all)
            
            # If PostgreSQL TimescaleDB is available, enable hypertables
            if "postgresql" in settings.DATABASE_URL.lower():
                try:
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;"))
                    await conn.execute(
                        text("SELECT create_hypertable('pnl_records', 'timestamp', if_not_exists => TRUE);")
                    )
                except Exception as ex:
                    logger.warning(f"TimescaleDB hypertable setup skipped/not available: {ex}")
                    
        logger.info("Database tables initialized successfully with WAL enabled.")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise e

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for obtaining async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
