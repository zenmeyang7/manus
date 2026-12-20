from datetime import datetime
from typing import AsyncGenerator, List, Optional, Type

from pydantic import TypeAdapter

from app.domain.externals.file_storage import FileStorage
from app.domain.externals.json_parser import JSONParser
from app.domain.externals.llm import LLM
from app.domain.externals.sandbox import Sandbox
from app.domain.externals.search import SearchEngine
from app.domain.externals.task import Task
from app.domain.models.app_config import A2AConfig, AgentConfig, MCPConfig
from app.domain.models.event import BaseEvent, DoneEvent, ErrorEvent, Event, MessageEvent, WaitEvent

import logging

from app.infrastructure.storage.postgres import get_uow
from app.domain.repositories.uow import IUnitOfWork
from app.domain.models.file import File
from app.domain.models.session import Session, SessionStatus
from app.domain.service.agent_task_runner import AgentTaskRunner
logger = logging.getLogger(__name__)

class AgentService:
    def __init__(self,
                 uow_factory:callable[[],IUnitOfWork],
                 llm:LLM,
                 agent_config:AgentConfig,
                 mcp_config:MCPConfig,
                 a2a_config:A2AConfig,
                 task_cls:Type[Task],
                 sandbox_cls:Type[Sandbox],
                 json_parser:JSONParser,
                 search_engine:SearchEngine,
                 file_storage:FileStorage,
                 )->None:
        
        self._task_cls = task_cls
        self._sandbox_cls = sandbox_cls
        self._llm=llm
        self._agnet_config=agent_config
        self._mcp_config=mcp_config
        self._a2a_config = a2a_config
        self._json_parser = json_parser
        self._search_engine = search_engine
        self._file_storage = file_storage
        self._uow_factory = uow_factory
        self._uow = uow_factory()

    async def _get_task(self,session:Session)->Optional[Task]:
        task_id = session.task_id
        if not task_id:
            return None
        return self._task_cls.get(task_id)

    async def _create_task(self,session:Session)->Task:
        """根据传递的会话创建一个新任务"""
        sandbox = None
        sandbox_id = session.sandbox_id
        if sandbox_id:
            sandbox = await self._sandbox_cls.get(sandbox_id)
        if not sandbox:
            sandbox = await self._sandbox_cls.create()
            session.sandbox_id = sandbox.id
            async with self._uow:
                await self._uow.session.save(session)

        browser = await sandbox.get_browser()
        if not browser:
            logger.error(f"获取沙箱{sandbox.id}中的浏览器实例失败")
            raise RuntimeError(f"获取沙箱{sandbox.id}中的浏览器实例失败")
        task_runner = AgentTaskRunner(
            llm=self._llm,
            agent_config=self._agnet_config,
            mcp_config=self._mcp_config,
            a2a_config=self._a2a_config,
            session_id=session.id,
            uow_factory=get_uow,
            file_storage=self._file_storage,
            json_parser=self._json_parser,
            browser=browser,
            search_engine=self._search_engine,
            sandbox=sandbox
        )

        task = self._task_cls.create(task_runner)
        session.task_id = task.id
        async with self._uow:
            await self._uow.session.save(session)
        return task

    async def chat(
            self,
            session_id:str,
            message:Optional[str],
            attachments:Optional[List[str]],
            latest_event_id:Optional[str],
            timestamp:Optional[datetime] = None
        )->AsyncGenerator[BaseEvent,None]:
        """根据传递的消息调用agent服务发起对话"""
        try:
            async with self._uow:
                
                session = await self._uow.session.get_by_id(session_id)
            if not session:
                logger.error(f"尝试与不存在的会话{session_id}对话")
                raise RuntimeError("任务会话不存在，请核实后重试")
            task = await self._get_task(session)
            if message:
                if session.status != SessionStatus.RUNNING or task is None:
                    task = await self._create_task(session)
                    if not task:
                        logger.error(f"会话{session_id}创建任务失败")
                        raise RuntimeError(f"会话{session_id}创建任务失败")
                    async with self._uow:
                        await self._uow.session.update_latest_message(
                        session_id=session_id,
                        message=message,
                        timestamp=timestamp or datetime.now()
                    )
                    # 根据附件id补全文件信息，避免历史消息中的附件丢失文件名、大小等字段
                    attachment_files:List[File] = []
                    if attachments:
                        for attachment_id in attachments:
                            async with self._uow:
                                file = await self._uow.file.get_by_id(attachment_id)
                            if file:
                                attachment_files.append(file)
                            else:
                                logger.warning(f"附件{attachment_id}不存在，已忽略")
                    # 创建一个人类消息事件
                    message_event = MessageEvent(
                        role="user",
                        message=message,
                        attachments=attachment_files,
                    )
                    # 将事件添加到输入流中
                    event_id = await task.input_stream.put(message=message_event.model_dump_json())
                    message_event.id = event_id
                    async with self._uow:
                        await self._uow.session.add_event(session.id,message_event)
                    await task.invoke()
                    logger.info(f"向会话{session_id}的任务的消息列表中写入用户问题")

            logger.info(f"会话{session_id}已启动")

            while task:
                event_id,event_str = await task.out_stream.get(start_id=latest_event_id,block_ms=1000)
                if event_str is None:
                    logger.debug(f"会话{session_id}输出队列中未发现事件内容")
                    if task.done:
                        break
                    continue
                latest_event_id = event_id

                # 使用pydantic提供的类型适配器将event_str转换为指定类类型
                event = TypeAdapter(Event).validate_json(event_str)
                event.id = event_id
                logger.debug(f"从会话{session_id}中获取事件:{type(event).__name__}")
                async with self._uow:
                    await self._uow.session.update_unread_message_count(session_id,0)
                yield event
                if isinstance(event,(DoneEvent,ErrorEvent,WaitEvent)):
                    break

            logger.info(f"会话{session_id}本轮运行已经结束")
                
        except  Exception as e:
            logger.error(f"任务会话{session_id}对话出错:{str(e)}")
            event = ErrorEvent(error=str(e))
            async with self._uow:
                await self._uow.session.add_event(session_id,event)

            yield event
        finally:
            # 会话完整传递给前端后，表示用户肯定收到了这些消息
            async with self._uow:
                await self._uow.session.update_unread_message_count(session_id,0)

    async def stop_session(self,session_id:str)->None:
        async with self._uow:
            session = await self._uow.session.get_by_id(session_id)

        if not session:
            logger.error(f"尝试停止不存在的会话[{session_id}]")
            raise RuntimeError("任务不存在，请核实后重试")

        task = await self._get_task(session)
        if task:
            task.cancel()

        async with self._uow:
            await self._uow.session.update_status(session_id,SessionStatus.COMPLETED)