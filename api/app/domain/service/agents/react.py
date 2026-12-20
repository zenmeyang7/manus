from typing import AsyncGenerator

from app.domain.models.event import ErrorEvent, Event, MessageEvent, StepEvent, StepEventStatus, ToolEvent, ToolEventStatus, WaitEvent
from app.domain.models.file import File
from app.domain.models.plan import ExecutionStatus, Plan,Step
from app.domain.models.message import Message

from .base import BaseAgent
from app.domain.service.prompt.system_prompt import SYSTEM_PROMPT
from app.domain.service.prompt.react import REACT_SYSTEM_PROMPT,EXECUTION_PROMPT,SUMMARIZE_PROMPT

class ReactAgent(BaseAgent):
    """基于react架构的agent"""
    name:str = "react"
    _system_prompt :str = SYSTEM_PROMPT+REACT_SYSTEM_PROMPT
    _format:str = "json_object" # 工具调用控制的是tool_calls，回复是控制content
    async def execute_step(self,plan:Plan,step:Step,message:Message)->AsyncGenerator[Event,None]:
        """根据传递的消息+规划+子步骤"""
        query = EXECUTION_PROMPT.format(
                step=step.description,
                message=message.message,
                attachments="\n".join(message.attachments),
                language=plan.language,
                )

        step.status = ExecutionStatus.RUNNING
        yield StepEvent(
            step=step,
            status=StepEventStatus.STARTED
        )
        async for event in self.invoke(query):
            # 判断事件类型进行操作
            if isinstance(event,ToolEvent):
                # message_ask_user 需要用户提供消息
                if event.function_name == "message_ask_user":
                    if event.status == ToolEventStatus.CALLING:
                        yield MessageEvent(
                             role = "assistant" ,
                             message = event.function_args.get("text","")  
                        )
                    elif event.status == ToolEventStatus.CALLED:
                        yield WaitEvent()
                        return
            elif isinstance(event,MessageEvent):
                step.status = ExecutionStatus.COMPLETED
                parsed_obj = await self._json_parser.invoke(event.message)
                new_step = Step.model_validate(parsed_obj)
                step.success = new_step.success
                step.result = new_step.result
                step.attachments = new_step.attachments
                yield StepEvent(
                    step = step,
                    status = StepEventStatus.COMPLETED,
                )
                if step.result:
                    yield MessageEvent(role="assistant",message=step.result)
                
            elif isinstance(event,ErrorEvent):
                step.status = ExecutionStatus.FAILED
                step.error = event.error
                yield StepEvent(step,status=StepEventStatus.FAILED)

            yield event
        if not step.done:
            step.status = ExecutionStatus.COMPLETED

    async def summarize(self)->AsyncGenerator[Event]:
        query = SUMMARIZE_PROMPT

        async for event in self.invoke(query):
            if isinstance(event,MessageEvent):
                parsed_object = await self._json_parser.invoke(event.message)
                message = Message.model_validate(parsed_object)
                attachments = [File(filepath=filepath) for filepath in message.attachments]
                yield MessageEvent(
                    role = "assistant",
                    message=message.message,
                    attachments=attachments
                )
            else:
                yield event      