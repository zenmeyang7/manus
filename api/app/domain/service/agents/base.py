from abc import ABC
import asyncio
import random
from typing import Any, AsyncGenerator, Dict, List, Optional
import uuid
from app.application.errors.exceptions import RetryableError, ToolExecutionError, is_retryable_error
from app.domain.models.app_config import AgentConfig
from app.domain.externals.json_parser import JSONParser
from app.domain.externals.llm import LLM
from app.domain.models.event import ErrorEvent, Event, MessageEvent,ToolEvent, ToolEventStatus
from app.domain.models.memory import Memory
from app.domain.models.message import Message
from app.domain.repositories.uow import IUnitOfWork
from app.domain.service.tools.base import BaseTool
from app.domain.models.tool_result import ToolResult
import logging
logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    name:str = "" #智能体名字
    _system_prompt:str = ""
    _format:Optional[str] = None
    _retry_interval:float = 1.0 #重试的间隔
    _tool_choice:Optional[str] = None

    def __init__(
            self,
            session_id:str,
            uow_factory:callable[[],IUnitOfWork],
            agent_config:AgentConfig,
            llm:LLM,
            json_parser:JSONParser,
            tools:List[BaseTool]
            ) -> None:
        self._session_id = session_id
        self._uow_factory = uow_factory
        self._uow = uow_factory()
        self._agent_config = agent_config
        self._llm = llm
        self._memory:Optional[Memory] = None
        self._json_parser = json_parser
        self._tools = tools

    def _get_available_tools(self) -> List[Dict[str,Any]]:
        available_tools = []
        for tool in self._tools:
            available_tools.extend(tool.get_tools())
        return available_tools

    async def _ensure_memory(self)->None:
        """确保智能体记忆是存在的"""
        if self._memory is None:
            async with self._uow:
                self._memory = await self._uow.session.get_memory(self._session_id,self.name)

    def _get_tool(self,tool_name:str) -> BaseTool:
        for tool in self._tools:
            if tool.has_tool(tool_name):
                return tool
        raise ValueError(f"未知工具{tool_name}")

    def _retry_delay(self,attempt:int)->float:
        """指数退避+抖动，避免多个任务在同一时刻集中重试"""
        backoff = min(self._retry_interval * (2 ** attempt),10.0)
        return backoff + random.uniform(0,0.5)

    async def _invoke_llm(self,messages:List[Dict[str,Any]],format:Optional[str]=None)->Dict[str,Any]:
        """调用语言模型并处理记忆内容"""
        await self._add_to_memory(messages)
        response_format = {"type":format if format else self._format}
        max_retries = self._agent_config.max_retries
        empty_responses = 0
        attempts = 0
        while attempts < max_retries:
            try:
                message = await self._llm.invoke(
                    messages=self._memory.get_messages(),
                    response_format=response_format,
                    tool_list=self._get_available_tools(),
                    tool_choice=self._tool_choice)
            except Exception as e:
                if not is_retryable_error(e):
                    # 鉴权失败、参数不合法等错误重试也不会成功，直接抛出
                    logger.error(f"智能体调用大模型失败(不可重试):{str(e)}",exc_info=True)
                    raise
                attempts += 1
                if attempts >= max_retries:
                    logger.error(f"智能体调用大模型失败，已重试{max_retries}次:{str(e)}",exc_info=True)
                    raise RetryableError(f"调用大模型失败，已重试{max_retries}次:{str(e)}") from e
                delay = self._retry_delay(attempts - 1)
                logger.warning(f"智能体调用大模型失败，{delay:.1f}s后发起第{attempts}次重试:{str(e)}")
                await asyncio.sleep(delay)
                continue

            if message.get("role") == "assistant":
                if not message.get("content") and not message.get("tool_calls"):
                    empty_responses += 1
                    if empty_responses >= max_retries:
                        raise RuntimeError("大模型多次返回空内容")
                    await self._add_to_memory([
                        {"role":"assistant","content":""},
                        {"role":"user","content":"AI无响应内容请继续"}
                    ])
                    continue
                filtered_message = {"role":"assistant","content":message.get("content")}
                if message.get("tool_calls"):
                    filtered_message["tool_calls"] = message.get("tool_calls")[:1]
            else:
                logger.warning(f"LLM响应内容无法确认消息角色:{message.get('role')}")
                filtered_message = message
            await self._add_to_memory([filtered_message])

            return filtered_message

        raise RuntimeError("调用大模型失败，重试次数已用尽")

    async def _invoke_tool(self,tool:BaseTool,tool_name:str,arguments:Dict[str,Any])->ToolResult:
        """调用工具。

        只有连接/超时/限流/服务端 5xx 这类暂时性错误才会重试；
        参数不合法、工具内部执行失败、LLM 工具调用错误等直接抛出。
        注意：工具返回 ToolResult(success=False) 属于业务结果，不是异常，不会重试。
        """
        max_retries = self._agent_config.max_retries
        for attempt in range(max_retries):
            try:
                return await tool.invoke(tool_name,**arguments)
            except Exception as e:
                if not is_retryable_error(e):
                    logger.error(f"调用工具{tool_name}出错(不可重试):{str(e)}",exc_info=True)
                    raise ToolExecutionError(f"工具{tool_name}执行出错:{str(e)}") from e
                if attempt >= max_retries - 1:
                    logger.error(f"调用工具{tool_name}失败，已重试{max_retries}次:{str(e)}",exc_info=True)
                    raise RetryableError(f"工具{tool_name}请求失败，已重试{max_retries}次:{str(e)}") from e
                delay = self._retry_delay(attempt)
                logger.warning(f"调用工具{tool_name}失败(可重试)，{delay:.1f}s后发起第{attempt+1}次重试:{str(e)}")
                await asyncio.sleep(delay)

        # 上面的循环要么返回结果，要么抛出异常，正常不会执行到这里
        raise RetryableError(f"工具{tool_name}调用失败")

    async def _add_to_memory(self,messages:List[Dict[str,Any]])->None:
        await self._ensure_memory()
        if self._memory.empty:
            self._memory.add_message({
                "role":"system",
                "content":self._system_prompt
            })
        self._memory.add_messages(messages)

        #将记忆持久化到记忆仓库中
        async with self._uow:
            await self._uow.session.save_memory(self._session_id,self.name,self._memory)

    async def compact_memory(self) -> None:
        await self._ensure_memory()
        self._memory.compact()
        async with self._uow:
            await self._uow.session.save_memory(self._session_id,self.name,self._memory)

    async def roll_back(self,message:Message)->None:
        """agent状态回滚，用于确保agent消息列表状态时正确的，用于发送新消息，暂停新消息,工具调用后需要后面有工具消息"""
        """为什么会执行回滚，用户新输入的消息打断了agent的执行，如果不是工具调用就无所谓，如果是则需要判断是不是等待用户的回复的工具"""
        """如果是等待用户回复的消息就不算打断，如果是其他的工具调用就应该回滚"""
        await self._ensure_memory()
        last_message = self._memory.get_last_message()
        #如果不是工具调用就返回了?
        if not last_message or not last_message.get("tool_calls") or len(last_message.get("tool_calls"))==0:
            return

        tool_call = last_message.get("tool_calls")[0]

        function_name = tool_call.get("function",{}).get("name")
        tool_call_id= tool_call.get("id")

        # 最后一条是工具调用并且是向用户寻求消息
        if function_name == "message_ask_user":
            self._memory.add_message(
                {
                    "role":"tool",
                    "tool_call_id":tool_call_id,
                    "function_name":function_name,
                    "content":message.model_dump_json()
                } 
            )
        else:
            self._memory.roll_back()
        async with self._uow:
            await self._uow.session.save_memory(self._session_id,self.name,self._memory)


    async def invoke(self,query:str,format:Optional[str]=None) -> AsyncGenerator[Event]:
        """传递消息+响应格式，调用程序生成异步迭代内容"""
        format = format if format else self._format

        message = await self._invoke_llm(
            [{"role":"user","content":query}],
            format
        )

        for _ in range(self._agent_config.max_iteration):
            if not message.get("tool_calls"):
                break

            tool_messages = []

            for tool_call in message["tool_calls"]:
                if not tool_call.get("function"):
                    continue;
                tool_call_id = tool_call["id"] or str(uuid.uuid4())
                function_name = tool_call["function"].get("name")
                function_args = await self._json_parser.invoke(tool_call["function"]["arguments"])

                tool = self._get_tool(function_name)

                yield ToolEvent(
                    tool_call_id=tool_call_id,
                    tool_name = tool.name,
                    function_name=function_name,
                    function_args=function_args,
                    status = ToolEventStatus.CALLING,
                )

                result = await self._invoke_tool(tool,function_name,function_args)

                yield ToolEvent(
                    tool_call_id=tool_call_id,
                    tool_name = tool.name,
                    function_name=function_name,
                    function_args=function_args,
                    function_result=result,
                    status = ToolEventStatus.CALLED,
                )

                tool_messages.append({
                    "role":"tool",
                    "tool_call_id":tool_call_id,
                    "function_name":function_name,
                    "content":result.model_dump_json(),
                })

            message = await self._invoke_llm(tool_messages)
        else:    
            yield ErrorEvent(error=f"超过最大迭代次数{self._agent_config.max_iteration}")
        yield MessageEvent(
            message = message.get("content") or ""
        )
