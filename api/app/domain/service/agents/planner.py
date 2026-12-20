from typing import AsyncGenerator, Optional

from app.domain.models.event import Event, MessageEvent, PlanEvent, PlanEventStatus
from app.domain.models.message import Message
from app.domain.models.plan import Plan, Step

from .base import BaseAgent
from app.domain.service.prompt.system_prompt import SYSTEM_PROMPT
from app.domain.service.prompt.planner import (PLANNER_SYSTEM_PROMPT,
                                               CREATE_PLANNER_PROMPT,UPDATE_PLANNER_PROMPT)
"""
PlannerAgent + ReactAgent

顺序：
1、PlannerAgent生成规划
2、循环取出规划中的子步骤，让ReactAgent执行，一次迭代
3、ReActAgent执行完每一个子任务后，需要将子步骤结果传递给PlannerAgent让其更新计划
4、循环取出固化中的滋补粥，让ReactAgent执行，一次迭代
5、...
6、直到所有子任务/步骤都完成，这时候将滋补粥的所有结果汇总进行总结(ReactAgent)

PlannerAgent：
- 功能：将用户的需求拆解为多个子任务+根据已完成的子任务更新规划
- 提示词：创建规划的prompt、更新规划的prompt

ReActAgent:
- 功能:迭代执行完每一个子任务、汇总所有的子任务进行总结
- 提示词:执行任务的prompt、汇总总结prompt
"""

class PlannerAgent(BaseAgent):
    name:str = "planner"
    _system_prompt = SYSTEM_PROMPT + PLANNER_SYSTEM_PROMPT
    _format:Optional[str] = "json_object"
    _tool_choice:Optional[str] = "none"

    async def create_plan(self,message:Message)->AsyncGenerator[Event,None]:
        """根据用户的传递消息创建计划/规划"""
        query = CREATE_PLANNER_PROMPT.format(
            message = message.message,
            attachments = "\n".join(message.attachments)
        )
        async for event in self.invoke(query):
            # 因为智能体因为使用json_object 正常情况下是MessageEvent
            if isinstance(event,MessageEvent):
                parsed_obj =await self._json_parser.invoke(event.message)
                plan = Plan.model_validate(parsed_obj)
                yield PlanEvent(
                    plan=plan,
                    status=PlanEventStatus.CREATED
                )
            else:
                yield event
                
    async def update_plan(self,plan:Plan,step:Step) -> AsyncGenerator[Event,None]:
        query = UPDATE_PLANNER_PROMPT.format(
            plan=plan.model_dump_json(),
            step = step.model_dump_json()
        )
        async for event in self.invoke(query):
            if isinstance(event,MessageEvent):
                parsed_json = await self._json_parser.invoke(event.message)
                update_plan = Plan.model_validate(parsed_json)

                new_steps = [Step.model_validate(step) for step in update_plan.steps]

                fisrt_pending_index = None
                for idx,step in enumerate(plan.steps):
                    if not step.done:
                        fisrt_pending_index = idx
                        break

                if fisrt_pending_index is not None:
                    update_steps = plan.steps[:fisrt_pending_index]
                    update_steps.extend(new_steps)
                    plan.steps = update_steps

                yield PlanEvent(plan=plan,status=PlanEventStatus.UPDATED)
                
            else:
                yield event

