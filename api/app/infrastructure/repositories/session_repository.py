from datetime import datetime
from typing import List, Optional

from app.domain.models.event import BaseEvent
from app.domain.models.file import File
from app.domain.models.memory import Memory
from app.domain.repositories.session_repositories import SessionRepository
from app.domain.models.session import Session,SessionStatus

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select,delete,update,cast
from sqlalchemy.dialects.postgresql import JSONB

from app.infrastructure.models.session import SessionModel

class DBSessionRepository(SessionRepository):
    def __init__(self,db_session:AsyncSession)->None:
        self.db_session = db_session

    async def save(self,session:Session)->None:
        stmt = select(SessionModel).where(SessionModel.id==session.id)
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()

        if not record:
            record = SessionModel.from_domain(session)
            self.db_session.add(record)
            return
        record.update_from_domain(session)

    async def get_all(self)->List[Session]:
        stmt = select(SessionModel).order_by(SessionModel.latest_message_at.desc())
        result = await self.db_session.execute(stmt)
        records = result.scalars().all()

        return [record.to_domain() for record in records]

    async def get_by_id(self, session_id:str)->Optional[Session]:
        stmt = select(SessionModel).where(SessionModel.id==session_id)
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()

        if not record:
            return None
        return record.to_domain()

    async def delete_by_id(self,session_id:str)->None:
        stmt = delete(SessionModel).where(SessionModel.id==session_id)
        await self.db_session.execute(stmt)

    async def update_title(self,session_id:str,title:str)->None:
        stmt = (
            update(SessionModel)
            .where(SessionModel.id==session_id)
            .values(title=title)
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在")

    async def update_latest_message(self, session_id:str, message:str, timestamp:datetime):
        stmt = (
            update(SessionModel)
            .where(SessionModel.id==session_id)
            .values(
                latest_message = message,
                latest_message_at=timestamp
            )
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在")

    async def update_status(self, session_id:str, status:SessionStatus)->None:
        stmt = (
            update(SessionModel)
            .where(SessionModel.id==session_id)
            .values(
                status=status,
            )
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在") 

    async def update_unread_message_count(self,session_id:str,count:int)->None:
        stmt = (
            update(SessionModel)
            .where(SessionModel.id==session_id)
            .values(
                unread_message_count=count,
            )
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在") 

    async def add_event(self,session_id:str,event:BaseEvent)->None:
        stmt = select(SessionModel).where(SessionModel.id==session_id).with_for_update()
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()
        if not record:
            raise ValueError(f"会话{session_id}不存在")
        record.events = [*(record.events or []),event.model_dump(mode="json")]

    async def add_file(self,session_id:str,file:File)->None:
        stmt = select(SessionModel).where(SessionModel.id==session_id).with_for_update()
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()
        if not record:
            raise ValueError(f"会话{session_id}不存在")
        record.files = [*(record.files or []),file.model_dump(mode="json")]

    async def remove_file(self,session_id:str,file_id:str)->None:
        stmt = select(SessionModel).where(SessionModel.id==session_id).with_for_update()
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()
        if not record:
            raise ValueError(f"会话{session_id}不存在")
        if not record.files:
            return
        original_length = len(record.files)
        new_files = [file for file in record.files if file.get("id")!=file_id]
        if len(new_files) == original_length:
            return
        record.files = new_files

    async def get_file_by_path(self, session_id:str, filepath:str)->Optional[File]:
        """根据文件路径获取文件信息"""
        stmt = select(SessionModel.files).where(SessionModel.id==session_id)
        result = await self.db_session.execute(stmt)
        files = result.scalar_one_or_none()

        if not files:
            return 

        for file in files:
            if file.get("filepath","") == filepath:
                return File(**file)

        return None

    async def increment_unread_message_count(self, session_id:str)->None:
        stmt = (
            update(SessionModel)
            .where(SessionModel.id == session_id)
            .values(
                unread_message_count = func.coalesce(SessionModel.unread_message_count,0)+1
            )
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在") 

    async def decrement_unread_message_count(self, session_id:str):
        stmt = (
            update(SessionModel)
                .where(SessionModel.id == session_id)
                .values(
                unread_message_count = func.greatest(func.coalesce(SessionModel.unread_message_count,0)-1,0)
                )
        )
        result= await self.db_session.execute(stmt)
        if result.rowcount == 0:
            raise ValueError(f"会话{session_id}不存在") 

    async def save_memory(self, session_id:str, agent_name:str, memory:Memory)->None:
        stmt = select(SessionModel).where(SessionModel.id==session_id).with_for_update()
        result = await self.db_session.execute(stmt)
        record = result.scalar_one_or_none()
        if not record:
            raise ValueError(f"会话{session_id}不存在")
        memories = dict(record.memories or {})
        memories[agent_name] = memory.model_dump(mode="json")
        record.memories = memories

    async def get_memory(self, session_id:str, agent_name:str)->Memory:
        stmt = select(SessionModel.memories[agent_name]).where(SessionModel.id==session_id)
        result = await self.db_session.execute(stmt)
        memory_data = result.scalar_one_or_none()
        if memory_data:
            return Memory(**memory_data)

        return Memory(messages=[])

    