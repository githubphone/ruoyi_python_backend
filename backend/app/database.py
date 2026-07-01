"""SQLAlchemy 异步引擎 + 会话工厂"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    """所有 ORM 模型的基类"""


# 异步引擎
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    pool_pre_ping=True,
)

# 异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖:获取异步数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def db_session() -> AsyncIterator[AsyncSession]:
    """上下文管理器形式(用于脚本/定时任务)"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """启动时初始化:验证连接 + 创建表(开发用)+ 灌入种子数据"""
    from sqlalchemy import text

    # 显式 import 全部模型,确保 Base.metadata 能发现所有表
    from app import models  # noqa: F401
    from app.scripts import seed  # 函数 seed.seed_data

    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    if settings.APP_DEBUG:
        # 开发模式:自动建表(生产用 Alembic 迁移)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        # 灌入种子数据(幂等)
        await seed.seed_data()