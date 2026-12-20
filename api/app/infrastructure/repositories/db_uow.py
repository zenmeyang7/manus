from typing import Optional

from app.domain.repositories.uow import T, IUnitOfWork
from sqlalchemy.ext.asyncio import async_sessionmaker,AsyncSession

from app.infrastructure.repositories.db_file_repository import DBFileRepository
from app.infrastructure.repositories.session_repository import DBSessionRepository


class DBUnitOfWork(IUnitOfWork):
    """基于Postgres数据库的Uow实例"""

    def __init__(self,session_factory:async_sessionmaker[AsyncSession])->None:
        self.session_factory = session_factory
        self.db_session:Optional[AsyncSession] = None
    async def commit(self):
        await self.db_session.commit()

    async def rollback(self):
        await self.db_session.rollback()

    async def __aenter__(self)->DBUnitOfWork:
        # 为每一个上下文开启一个新对话
        self.db_session = self.session_factory()
        self.file = DBFileRepository(self.db_session)
        self.session = DBSessionRepository(self.db_session)
        return self

    async def __aexit__(self, exc_type, exc_val, exe_tb):
        try:
            if exc_type:
                await self.rollback()
            else:
                await self.commit()
        finally:
            await self.db_session.aclose()
