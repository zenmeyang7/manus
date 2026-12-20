from abc import ABC,abstractmethod
from typing import TypeVar

from .file_repository import FileRepository
from .session_repositories import SessionRepository

T = TypeVar("T",bound="IUnitOfWork")

class IUnitOfWork(ABC):
    file:FileRepository
    session:SessionRepository

    @abstractmethod
    async def commit(self):
        """提交数据库数据持久化"""
        ...

    @abstractmethod
    async def rollback(self):
        """数据库回滚"""
        ...

    @abstractmethod
    async def __aenter__(self,T)->T:
        """进入上下文"""
        ...

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exe_tb):
        """退出上下文"""
        ...

