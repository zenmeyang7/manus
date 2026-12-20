from datetime import datetime
from typing import Protocol,Optional,List

from app.domain.models.event import BaseEvent
from app.domain.models.file import File
from app.domain.models.session import Session
from app.domain.models.session import SessionStatus
from app.domain.models.memory import Memory

class SessionRepository(Protocol):
    async def save (self,session:Session)->None:
        """保存会话"""
        ...

    async def get_all(self)->List[Session]:
        """取出所有会话"""
        ...

    async def get_by_id(self,session_id:str)->Optional[Session]:
        """通过id找到会话"""
        ...

    async def delete_by_id(self,session_id:str) -> None:
        """根据会话id删除会话"""
        ...

    async def update_title(self,session_id:str,title:str)->None:
        ...

    async def update_latest_message(self,session_id:str,message:str,timestamp:datetime)->None:
        ...

    async def update_unread_message_count(self,session_id:str,count:int)->None:
        ...

    async def increment_unread_message_count(self,session_id:str)->None:
        ...

    async def decrement_unread_message_count(self,session_id:str)->None:
        ...

    async def update_status(self,session_id:str,status:SessionStatus)->None:
        ...

    async def add_event(self,session_id:str,event:BaseEvent)->None:
        ...

    async def add_file(self,session_id:str,file:File)->None:
        ...

    async def remove_file(self,session_id,file_id:str)->None:
        ...

    async def get_file_by_path(self,filepath:str)->Optional[File]:
        """查询会话中的文件信息"""

    async def save_memory(self,session_id:str,agent_name:str,memory:Memory)->None:
        ...

    async def get_memory(self,session_id:str,agent_name:str)->Memory:
        """根据传递的会话id+agent名字传递记忆"""