from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.domain.models.file import File
from app.interface.schemas.event import AgentSSEEvent
from app.domain.models.session import SessionStatus

class CreateSessionResponse(BaseModel):
    session_id:str # 会话id

class ListSessionItem(BaseModel):
    session_id:str = ""
    title:str
    latest_message:str =""
    latest_message_at:Optional[datetime] = Field(default_factory=datetime.now)
    status:SessionStatus = SessionStatus.PEDDING
    unread_message_count:int

class ListSessionResponse(BaseModel):
    sessions:List[ListSessionItem]

class ChatRequest(BaseModel):
    message: Optional[str] = None #人类消息
    attachments:Optional[List[str]] = None # 附件类
    event_id:Optional[str] = None
    timestampt:Optional[datetime] = None

class GetSessionResponse(BaseModel):
    session_id:str
    title:Optional[str] = None
    status:SessionStatus
    events:List[AgentSSEEvent] = Field(default_factory=list)

class GetSessionFileResponse(BaseModel):
    files:List[File] = Field(default_factory=list)

class FileReadRequst(BaseModel):
    filepath:str

class FileReadResponse(BaseModel):
    filepath:str
    content:str

class ShellReadRequest(BaseModel):
    shell_session_id:str # shell会话id

class ConsoleRecord(BaseModel):
    ps1:str
    command:str
    output:str

class ShellReadResponse(BaseModel):
    shell_session_id:str
    output:str
    console_recorad:List[ConsoleRecord]