import logging

from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine,create_async_engine,async_sessionmaker,AsyncSession
from app.domain.repositories.uow import IUnitOfWork
from app.infrastructure.repositories.db_uow import DBUnitOfWork
from core.config import get_settings
from functools import lru_cache

logger = logging.getLogger(__name__)


class Postgres:
    def __init__(self):
        self._engine :Optional[AsyncEngine] = None
        self._session_factory:Optional[async_sessionmaker] = None

        self._settings = get_settings()

    async def init(self):
        if self._engine:
            logger.warning("引擎已经初始化")

        try:
            self._engine = create_async_engine(
                self._settings.sqlalchemy_database_url,
            )
            logger.info("postgres初始化成功")

            #创建会话工厂
            self._session_factory = async_sessionmaker(
                autoflush=False,
                bind = self._engine
            )
            logger.info("Postgres的会话工厂创建完毕")

            async with self._engine.begin() as async_coon:
                await async_coon.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'))
                logger.info("成功连接Postgres并安装uuid-ossp")
        except Exception as e:
            logger.error(f"连接Postgres失败:{str(e)}")
            raise

    async def shutdown(self):
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("成功关闭Postgres连接")
            
        get_postgres.cache_clear()

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            raise RuntimeError("Postgres未初始化，请先调用init(函数初始化)")
        return self._session_factory

@lru_cache
def get_postgres()->Postgres:
    return Postgres()

async def get_db_session()->AsyncSession:
    """FastAPI依赖项，用于在每个请求中一步获取数据库会话实例，确保会话在正确使用后被关闭"""
    db = get_postgres()
    session_factory =db.session_factory

    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception as _:
            await session.rollback()
            raise

def get_session_factory():
    db = get_postgres()
    session_factory =db.session_factory
    return session_factory

def get_uow()->IUnitOfWork:
    return DBUnitOfWork(session_factory=get_session_factory())