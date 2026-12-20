from typing import List, Type

from app.application.errors.exceptions import NotFoundError,SeverRequestError
from app.domain.externals.sandbox import Sandbox
from app.domain.models.file import File
from app.domain.models.session import Session
from app.domain.repositories.uow import IUnitOfWork
from app.interface.schemas.session import FileReadResponse,ShellReadResponse

class SessionService:
    def __init__(self,uow_factory:callable[[],IUnitOfWork],
                 sandbox_cls:Type[Sandbox])->None:
        """构造函数，完成会话服务初始化"""
        self._uow_factory = uow_factory
        self._sandbox_cls = sandbox_cls

    async def create_session(self)->Session:
        session = Session(
            title="新对话"
        )
        async with self._uow_factory() as uow:
            await uow.session.save(session)
        return session

    async def get_all_sessions(self)->List[Session]:
        async with self._uow_factory() as uow:
            sessions = await uow.session.get_all()
        return sessions

    async def clear_unread_message_count(self,session_id)->None:
        async with self._uow_factory() as uow:
            await uow.session.update_unread_message_count(session_id,0)

    async def delete_session(self,session_id:str)->None:
        async with self._uow_factory() as uow:
            session = await uow.session.get_by_id(session_id)
            if not session:
                raise NotFoundError(f"会话{session_id}不存在")
            await uow.session.delete_by_id(session_id)

    async def get_session(self,session_id:str)->Session:
        async with self._uow_factory() as uow:
            return await uow.session.get_by_id(session_id)

    async def get_session_files(self,session_id:str)->List[File]:
        async with self._uow_factory() as uow:
            session = await uow.session.get_by_id(session_id)
        if not session:
            raise RuntimeError(f"当前会话不存在{session_id}")
        return session.files

    async def read_file(self,session_id:str,filepath:str)->FileReadResponse:
        async with self._uow_factory() as uow:
            session = await uow.session.get_by_id(session_id)
        if not session:
            raise RuntimeError(f"当前会话不存在{session_id}")

        if not session.sandbox_id:
            raise NotFoundError("当前会话无沙箱环境")
        sandbox =  await self._sandbox_cls.get(session.sandbox_id)
        if not sandbox:
            raise NotFoundError("当前会话沙箱不存在或者已被销毁")
        result = await sandbox.read_file(filepath)
        if result.success:
            return FileReadResponse(filepath=filepath, content=result.data or "")

        raise SeverRequestError(result.msg)

    async def read_shell_output(self,session_id:str,shell_session_id:str)->ShellReadResponse:
        async with self._uow_factory() as uow:
            session = await uow.session.get_by_id(session_id)
        if not session:
            raise RuntimeError(f"当前会话不存在{session_id}")

        if not session.sandbox_id:
            raise NotFoundError("当前会话无沙箱环境")
        sandbox =  await self._sandbox_cls.get(session.sandbox_id)
        if not sandbox:
            raise NotFoundError("当前会话沙箱不存在或者已被销毁")
        result = await sandbox.read_shell_output(session_id=shell_session_id,console=True)
        if result.success:
            return ShellReadResponse(**result.data)
        raise SeverRequestError(result.msg)

    async def get_vnc_url(self,session_id:str)->str:
        async with self._uow_factory() as uow:
            session = await uow.session.get_by_id(session_id)
        if not session:
            raise RuntimeError(f"当前会话不存在{session_id}")

        if not session.sandbox_id:
            raise NotFoundError("当前会话无沙箱环境")
        sandbox =  await self._sandbox_cls.get(session.sandbox_id)
        return sandbox.vnc_url