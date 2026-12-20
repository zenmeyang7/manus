from pydantic import BaseModel,Field
from typing import Optional,List,Dict
from datetime import datetime
import uuid
from enum import Enum

from app.domain.models.plan import Plan

from .event import Event,PlanEvent
from .file import File
from .memory import Memory

class SessionStatus(str,Enum):
    PEDDING = "pending"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"

class Session(BaseModel):
    id:str = Field(default_factory=lambda:str(uuid.uuid4()))
    sandbox_id:Optional[str] = None
    task_id:Optional[str] = None
    title:str = ""
    unread_message_count:int = 0
    latest_message:str = ""
    latest_message_at:Optional[datetime] = Field(default_factory=datetime.now)
    events:List[Event] =Field(default_factory=list)
    files:List[File] = Field(default_factory=list)
    memories:Dict[str,Memory] =Field(default_factory=dict)
    status:SessionStatus = SessionStatus.PEDDING
    updated_at:datetime = Field(default_factory=datetime.now)
    created_at:datetime = Field(default_factory=datetime.now)

    def get_latest_plan(self)->Optional[Plan]:
        for event in reversed(self.events):
            if isinstance(event,PlanEvent):
                return event.plan

        return None