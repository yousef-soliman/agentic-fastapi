import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.base.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
)
AsyncSessionFactory = async_sessionmaker(
    engine,
    autocommit=False,
    autoflush=False,
)


async def get_session() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency yielding a request-scoped session."""
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()  # Commit only if the request is successful
        except Exception as e:
            await session.rollback()
            logger.error(f"Error during database session: {e}")
            raise
        finally:
            await session.close()


SessionDep = Annotated[AsyncSession, Depends(get_session)]
"""Reusable FastAPI dependency alias: `def route(session: SessionDep): ...`"""


@asynccontextmanager
async def get_session_context() -> AsyncGenerator[AsyncSession]:
    """Session context manager for use outside of request handling (scripts, cron)."""
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Error during database session: {e}")
            raise
        finally:
            await session.close()
