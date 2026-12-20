from typing import AsyncGenerator, Optional

from app.domain.externals.browser import Browser
from app.domain.externals.json_parser import JSONParser
from app.domain.externals.llm import LLM
from app.domain.externals.sandbox import Sandbox
from app.domain.externals.search import SearchEngine
from app.domain.models.app_config import AgentConfig
from app.domain.models.event import BaseEvent, MessageEvent, PlanEvent, PlanEventStatus, TitleEvent
from app.domain.models.message import Message
from app.domain.service.agents.planner import PlannerAgent
from app.domain.service.agents.react import ReactAgent
from app.domain.service.tools.a2a import A2ATool
from app.domain.service.tools.browser import BrowserTool
from app.domain.service.tools.file import FileTool
from app.domain.service.tools.mcp import MCPTool
from app.domain.service.tools.message import MessageTool
from app.domain.service.tools.search import SearchTool
from app.domain.service.tools.shell import ShellTool
from app.domain.models.plan import ExecutionStatus, Plan
from app.domain.models.event import DoneEvent
from app.domain.models.session import SessionStatus
from .base import BaseFlow,FlowStatus
from app.domain.repositories.uow import IUnitOfWork

import logging
logger = logging.getLogger(__name__)


class PlannerReactFlow(BaseFlow):
    def __init__(
            self,
            llm:LLM,
            agent_config:AgentConfig,
            session_id:str,
            uow_factory:callable[[],IUnitOfWork],
            json_parser:JSONParser,
            browser:Browser,
            search_engine:SearchEngine,
            mcp_tool:MCPTool,
            a2a_tool:A2ATool,
            sandbox:Sandbox
                 )->None:
        self._session_id = session_id
        self._uow_factory = uow_factory
        self._uow = uow_factory()
        self.status = FlowStatus.IDLE
        self._finished = False
        self.plan:Optional[Plan] =None
        tools = [
            FileTool(sandbox=sandbox),
            ShellTool(sandbox=sandbox),
            BrowserTool(browser=browser),
            SearchTool(search_engine=search_engine),
            MessageTool(),
            mcp_tool,
            a2a_tool,
        ]

        self.planner = PlannerAgent(
            session_id=session_id,
            uow_factory=uow_factory,
            agent_config=agent_config,
            llm=llm,
            json_parser=json_parser,
            tools=tools
        )
        self.react = ReactAgent(
            session_id=session_id,
            uow_factory=uow_factory,
            agent_config=agent_config,
            llm = llm,
            json_parser=json_parser,
            tools=tools
        )
    @property
    def done(self)->bool:
        return self._finished

    async def invoke(self,message:Message) -> AsyncGenerator[BaseEvent,None]:
        """传递消息、运行流"""
        async with self._uow:
            session = await self._uow.session.get_by_id(self._session_id)
        if not session:
            raise ValueError(f"会话[{self._session_id}不存在，请核实后尝试]")
        # 是不是空闲
        # 如果不是则有可能有两种状态
        # 任务未结束，还在运行，但是用户又传递一条消息
        # -agent还在等待人类输入，这时候人类输入了
        # 这时候需要处理历史消息列表
        if session.status != SessionStatus.PEDDING:
            logger.debug(f"会话未处于空闲状态，回滚数据确保消息格式争取")
            # 解析最后一条信息，如果是工具调用并且是像用户提问的话，就不回滚，
            self.planner.roll_back(message)
            self.react.roll_back(message)

        if session.status == SessionStatus.RUNNING:
            self.status = FlowStatus.PLANNING

        if session.status == SessionStatus.WAITING:
            logger.debug(f"会话状态正在等待人类的输入")
            self.status = FlowStatus.EXECUTING
        async with self._uow:
            await self._uow.session.update_status(self._session_id,SessionStatus.RUNNING)

        self.plan = session.get_latest_plan()
        logger.info(f"Planner&React流接收消息:{message.message[:50]}")

        # 永远是未完成的步骤
        step = None

        while True:
            # 如果流的状态未空闲未空闲
            if self.status == FlowStatus.IDLE:
                self.status = FlowStatus.PLANNING
            elif self.status == FlowStatus.PLANNING:
                logger.info(f"Planer&React开始创建plan")
                async for event in self.planner.create_plan(message):
                    if isinstance(event,PlanEvent) and event.status == PlanEventStatus.CREATED:
                        self.plan = event.plan
                        logger.info(f"Planner&React流成功创建计划,共计{len(event.plan.steps)}")
                        yield TitleEvent(title=event.plan.title)
                        yield MessageEvent(role="assistant",message=event.plan.message)
                    yield event

                self.status = FlowStatus.EXECUTING
                if not self.plan or len(self.plan.steps)==0:
                    logger.info("流创建计划失败或者无子步骤")
                    self.status = FlowStatus.COMPLETED
                    logger.info(f"Planner&React流状态从{FlowStatus.PLANNING}变成{FlowStatus.COMPLETED}")
            elif self.status == FlowStatus.EXECUTING:
                self.plan.status = ExecutionStatus.RUNNING
                step = self.plan.get_next_step()

                if not step:
                    self.status = FlowStatus.SUMMARIZING
                    continue
                async for event in self.react.execute_step(self.plan,step,message):
                    yield event

                # 压缩上下文执行记忆,避免上下文腐化
                logger.info(f"压缩{self.react.name}Agent记忆/上下文")
                await self.react.compact_memory()
                logger.info(f"Planner&React流状态从{FlowStatus.EXECUTING}变成{FlowStatus.UPDATING}")
                self.status = FlowStatus.UPDATING
            elif self.status == FlowStatus.UPDATING:
                logger.info(f"Planner&react流开始更新计划")
                async for event in self.planner.update_plan(self.plan,step):
                    yield event
                logger.info(f"Planner&React流状态从{FlowStatus.UPDATING}变成{FlowStatus.EXECUTING}")
                self.status = FlowStatus.EXECUTING
            elif self.status == FlowStatus.SUMMARIZING:
                async for event in self.react.summarize():
                    yield event
                logger.info(f"Planner&React流状态从{FlowStatus.SUMMARIZING}变成{FlowStatus.COMPLETED}")
                self.status = FlowStatus.COMPLETED
            elif self.status == FlowStatus.COMPLETED:
                self.plan.status = ExecutionStatus.COMPLETED
                self.status = FlowStatus.IDLE
                yield PlanEvent(status = PlanEventStatus.COMPLETED,plan=self.plan)
                break

        self._finished = True
        yield DoneEvent()