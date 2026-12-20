from abc import ABC,abstractmethod
from enum import Enum
from typing import AsyncGenerator
from app.domain.models.event import BaseEvent
from app.domain.models.message import Message

class FlowStatus(str,Enum):
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    SUMMARIZING = "summarizing"
    UPDATING = "updating"
    COMPLETED = "completed"

class BaseFlow(ABC):
    """基础流抽象类"""
    @abstractmethod
    async def invoke(self,message:Message)->AsyncGenerator[BaseEvent,None]:
        """流调用函数，返回可迭代的基础事件"""
        ...


    @property
    @abstractmethod
    def done(self)->None:
     ...
