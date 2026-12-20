from datetime import datetime
from typing import Annotated, Any, Dict, List, Literal, Optional, Union
import uuid
from enum import Enum

from app.domain.models.search import SearchResultItem
from .plan import Plan,Step
from pydantic import BaseModel,Field
from .file import File
from .tool_result import ToolResult
class PlanEventStatus(str,Enum):
    CREATED = "created"
    UPDATED = "updated"
    COMPLETED = "completed"

class StepEventStatus(str,Enum):
    STARTED = "strat"
    FAILED = "failed"
    COMPLETED = "completed"

class ToolEventStatus(str,Enum):
    CALLING="calling"
    CALLED = "called"

class BaseEvent(BaseModel):
    """基础事件类型"""
    id:str = Field(default_factory=lambda:str(uuid.uuid4()))
    type:Literal[""] = ""
    created_at:datetime = Field(default_factory=datetime.now)

class PlanEvent(BaseEvent):
    type:Literal["plan"] = "plan"
    plan:Plan
    status:PlanEventStatus = PlanEventStatus.CREATED

class TitleEvent(BaseEvent):
    type:Literal["title"] = "title"
    title:str =  ""

class StepEvent(BaseEvent):
    type:Literal["step"] ="step"
    step:Step
    status:StepEventStatus = StepEventStatus.STARTED

class MessageEvent(BaseEvent):
    type:Literal["message"] = "message"
    role:Literal["user","system","assistant"] = "assistant"
    message:str = ""
    attachments:List[File] = Field(default_factory=list)

class BrowserToolContent(BaseModel):
    screenshot:str

class SearchToolContent(BaseModel):
    results:List[SearchResultItem]

class ShellToolContent(BaseModel):
    console:Any

class FileToolContent(BaseModel):
    content:str

class McpToolContent(BaseModel):
    result:Any

class A2AToolContent(BaseModel):
    a2a_result:Any

ToolContent = Union[
    BrowserToolContent,
    McpToolContent,
    SearchToolContent,
    ShellToolContent,
    FileToolContent,
    A2AToolContent
    ]

class ToolEvent(BaseEvent):
    type:Literal["tool"] ="tool"
    tool_call_id:str #工具调用id
    tool_name:str #工具的名字
    tool_content:Optional[ToolContent] = None #工具扩展内容
    function_name:str # 函数调用函数
    function_args:Dict[str,Any]
    function_result:Optional[ToolResult] = None
    status:ToolEventStatus = ToolEventStatus.CALLING

class WaitEvent(BaseEvent):
    type:Literal["wait"] = "wait"

class ErrorEvent(BaseEvent):
    type:Literal["error"] = "error"
    error:str = ""

class DoneEvent(BaseEvent):
    type:Literal["done"] = "done"

Event =Annotated[ Union[
    PlanEvent,
    TitleEvent,
    ToolEvent,
    StepEvent,
    WaitEvent,
    ErrorEvent,
    DoneEvent,
    MessageEvent
],
    Field(discriminator="type")
]