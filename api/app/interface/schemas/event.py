
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Self, Type, Union, get_args

from pydantic import BaseModel, ConfigDict, Field

from app.domain.models.event import Event, PlanEvent, StepEvent, ToolEvent, ToolEventStatus
from app.domain.models.file import File
from app.domain.models.plan import ExecutionStatus

class BaseEventData(BaseModel):
    event_id:Optional[str] = None # 事件id
    created_at:datetime = Field(default_factory=datetime.now) # 事件时间

    model_config = ConfigDict(
        json_encoders={
            datetime:lambda v:int(v.timestamp())
        }
    )

    @classmethod
    def base_event_data(cls,event:Event)->Dict[str,Any]:
        """类方法，用于将时间Domain模型转换为基础数据字典"""
        data = {
            "event_id":event.id,
            "created_at":int(event.created_at.timestamp())
        }
        return data

    @classmethod
    def from_event(cls,event:Event) -> Self:
        return cls(
            **cls.base_event_data(event),
            **event.model_dump(mode="json",exclude={"id","type","created_at"})
        )


class BaseSSEEvent(BaseModel):
    event:str
    data:BaseEventData

    @classmethod
    def from_event(cls,event:Event)->Self:
        data_class:Type[BaseEventData] = cls.__annotations__.get("data",BaseEventData)

        return cls(
            event=event.type,
            data=data_class.from_event(event),
        )

class CommonEventData(BaseEventData):
    model_config = ConfigDict(
        json_encoders={
            datetime:lambda v:int(v.timestamp()),
        },
        extra="allow"
    )

class CommonSSEEvent(BaseSSEEvent):
    event:str
    data:CommonEventData

class MessageEventData(BaseEventData):
    role:Literal["user","system","assistant"] = "assistant"
    message:str = ""
    attachments:List[File] = Field(default_factory=list)

class MessageSSEEvent(BaseSSEEvent):
    event:Literal["message"] = "message"
    data:MessageEventData

    @classmethod
    def from_event(cls, event):
        return cls(
            data = MessageEventData(
                **BaseEventData.base_event_data(event),
                role = event.role,
                message = event.message,
                attachments=event.attachments
            )
        )

class TitleEventData(BaseEventData):
    title:str

class TitleSSEEvent(BaseSSEEvent):
    event:Literal["title"] = "title"
    data :TitleEventData

class StepEventData(BaseEventData):
    id:str
    status:ExecutionStatus
    description:str

class StepSSEEvent(BaseSSEEvent):
    event:Literal["step"] = "step"
    data :StepEventData

    @classmethod
    def from_event(cls,event:StepEvent) -> Self:
        return cls(
            data=StepEventData(
                **BaseEventData.base_event_data(event),
                status=event.step.status,
                id=event.step.id,
                description=event.step.description
            )
        )

class PlanEventData(BaseEventData):
    steps:List[StepEventData]

class PlanSSEEvent(BaseSSEEvent):
    event:Literal["plan"] = "plan"
    data :PlanEventData

    @classmethod
    def from_event(cls,event:PlanEvent)->Self:
        return cls(
            data=PlanEventData(
                **BaseEventData.base_event_data(event),
                steps=[
                    StepEventData(
                        **BaseEventData.base_event_data(event),
                        id=step.id,
                        status = step.status,
                        description=step.description
                    )
                    for step in event.plan.steps
                ]
            )
        )

class ToolEventData(BaseEventData):
    tool_call_id:str
    name:str
    status:ToolEventStatus
    function:str
    args:Dict[str,Any]
    content:Any

class ToolSSEEvent(BaseSSEEvent):
    event:Literal["tool"] = "tool"
    data :ToolEventData

    @classmethod
    def from_event(cls,event:ToolEvent)->Self:
        return cls(
            data=ToolEventData(
                **BaseEventData.base_event_data(event),
                tool_call_id=event.tool_call_id,
                name = event.tool_name,
                status=event.status,
                function=event.function_name,
                args=event.function_args,
                content = event.tool_content
            )
        )

class DoneSSEEvent(BaseSSEEvent):
    event:Literal["done"] = "done"

class WaitSSEEvent(BaseSSEEvent):
    event:Literal["wait"] = "wait"

class ErrorEventData(BaseEventData):
    error:str

class ErrorSSEEvent(BaseSSEEvent):
    event:Literal["error"] = "error"
    data:ErrorEventData

AgentSSEEvent = Union[
    CommonSSEEvent,
    MessageSSEEvent,
    TitleSSEEvent,
    ToolSSEEvent,
    PlanSSEEvent,
    StepSSEEvent,
    WaitSSEEvent,
    ErrorSSEEvent,
    DoneSSEEvent
]

@dataclass
class EventMapping:
    sse_event_class:Type[BaseSSEEvent]
    data_class:Type[BaseEventData]
    event_type:str

class EventMapper:
    """事件映射类,利用python自身提供的自省机制，将业务逻辑中的Event转换为适合流式传输的AgentEvent"""
    _cache_mapping:Optional[Dict[str,EventMapping]] = None

    @staticmethod
    def _get_event_type_mapping()->Dict[str,EventMapping]:
        if EventMapper._cache_mapping is not None:
            return EventMapper._cache_mapping

        sse_event_classes = get_args(AgentSSEEvent)
        mapping = {}
        for sse_event_class in sse_event_classes:
            if sse_event_class == BaseSSEEvent:
                continue
            if hasattr(sse_event_class,"__annotations__") and "event" in sse_event_class.__annotations__:
                event_field = sse_event_class.__annotations__["event"]
                if hasattr(event_field,"__args__") and len(event_field.__args__) >0:
                    event_type = event_field.__args__[0]
                    data_class = None
                    if hasattr(sse_event_class,"__annotations__") and "data" in sse_event_class.__annotations__:
                        data_class = sse_event_class.__annotations__["data"]
                    mapping[event_type] = EventMapping(
                        sse_event_class=sse_event_class,
                        data_class = data_class,
                        event_type=event_type
                    )
        EventMapper._cache_mapping = mapping
        return mapping

    @staticmethod
    def event_to_sse_event(event:Event) -> AgentSSEEvent:
        event_type_mapping = EventMapper._get_event_type_mapping()
        event_mapping = event_type_mapping.get(event.type)

        if event_mapping:
            sse_event = event_mapping.sse_event_class.from_event(event)
            return sse_event

        return CommonSSEEvent.from_event(event)

    @staticmethod
    def events_to_sse_events(events:List[Event]) -> List[AgentSSEEvent]:
        return list(
            filter(lambda x:x is not None,[
                EventMapper.event_to_sse_event(event) for event in events
            ])
        )
