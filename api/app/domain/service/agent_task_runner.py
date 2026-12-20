import asyncio
import io
from typing import AsyncGenerator, BinaryIO, List
import uuid


from fastapi import UploadFile
from pydantic import TypeAdapter

from app.domain.models.message import Message
from app.domain.models.search import SearchResult
from app.domain.models.session import SessionStatus
from app.domain.externals.browser import Browser
from app.domain.externals.file_storage import FileStorage
from app.domain.externals.json_parser import JSONParser
from app.domain.externals.llm import LLM
from app.domain.externals.sandbox import Sandbox
from app.domain.externals.search import SearchEngine
from app.domain.externals.task import Task, TaskRunner
from app.domain.models.app_config import A2AConfig, AgentConfig, MCPConfig
from app.domain.models.event import A2AToolContent, BaseEvent, BrowserToolContent, DoneEvent, ErrorEvent, Event, FileToolContent, McpToolContent, MessageEvent, SearchToolContent, ShellToolContent, TitleEvent, ToolEvent, ToolEventStatus, WaitEvent
from app.domain.models.tool_result import ToolResult
from app.domain.service.flow.planner_react import PlannerReactFlow
from app.domain.service.tools.a2a import A2ATool
from app.domain.service.tools.mcp import MCPTool
from app.domain.models.file import File
from app.domain.repositories.uow import IUnitOfWork

import logging
logger= logging.getLogger(__name__)

class AgentTaskRunner(TaskRunner):

    def __init__(
            self,
            llm:LLM,
            agent_config:AgentConfig,
            mcp_config:MCPConfig,
            a2a_config:A2AConfig,
            session_id:str,
            uow_factory:callable[[],IUnitOfWork],
            file_storage:FileStorage,
            json_parser:JSONParser,
            browser:Browser,
            search_engine:SearchEngine,
            sandbox:Sandbox,
    )->None:
        self._uow_facotry = uow_factory
        self._uow = uow_factory()
        self._session_id = session_id
        self._sandbox = sandbox
        self._mcp_config = mcp_config
        self._mcp_tool = MCPTool()
        self._a2a_config = a2a_config
        self._a2a_tool = A2ATool()
        self._file_storage = file_storage
        self._browser = browser
        self._flow = PlannerReactFlow(
            llm=llm,
            agent_config=agent_config,
            session_id=session_id,
            uow_factory=uow_factory,
            json_parser=json_parser,
            browser=browser,
            search_engine=search_engine,
            mcp_tool=self._mcp_tool,
            a2a_tool=self._a2a_tool,
            sandbox=sandbox
        )

    async def _put_and_add_event(self,task:Task,event:Event)->None:
        """往指定任务的消息队列中添加事件"""
        event_id = await task.out_stream.put(event.model_dump_json())
        event.id = event_id
        async with self._uow:
            await self._uow.session.add_event(self._session_id,event)

    @classmethod
    async def _pop_event(cls,task:Task)->Event:
        event_id,event_str = await task.input_stream.pop()
        if event_str is None:
            logger.warning(f"AgentTaskRunner接收到空消息")
            return
        event = TypeAdapter(Event).validate_json(event_str)
        event.id = event_id
        return event

    async def _sync_file_to_sandbox(self,file_id:str)->File:
        """根据文件id将文件同步在沙箱中"""
        try:
            # 从对象存储下载文件内容及元信息
            file_data,file = await self._file_storage.download_file(file_id)
            filepath = f"/home/ubuntu/upload/{file.filename}"
            tool_result = await self._sandbox.upload_file(
                file_data=file_data,
                filepath=filepath,
                filename=file.filename
            )
            if tool_result.success:
                file.filepath = filepath
                async with self._uow:
                    await self._uow.file.save(file)
                return file
        except Exception as e:
            logger.exception(f"AgentRunner同步文件{file_id}失败:{str(e)}")

    async def _sync_message_attachments_to_sandbox(self,event:MessageEvent)->None:
        """将消息事件中的附件同步到沙箱中和会话库中"""
        attachments:List[str] = []
        try:
            if event.attachments:
                for attachment in event.attachments:
                    # 根据同步文件的id将数据同步到沙箱中
                    file=await self._sync_file_to_sandbox(attachment.id)
                    if file:
                        attachments.append(file)
                        async with self._uow:
                            await self._uow.session.add_file(self._session_id,file)
                    event.attachments = attachments
        except Exception as e:
            logger.exception(f"AgentTaskRunner同步消息附件到沙箱失败:{str(e)}")

    @classmethod
    def _get_stream_size(cls,f:BinaryIO)->int:
        """根据传递的文件流，获取计算文件的大小"""
        # 记录当前文件指针的位置
        current_pos = f.tell()
        # 将指针移动到文件末尾,seek:0,偏移量 2:相对文件末尾
        f.seek(0,2)
        size = f.tell()
        f.seek(current_pos)
        return size

    async def _sync_file_to_storage(self,filepath:str)->File:
        try:
            async with self._uow:
                file = await self._uow.session.get_file_by_path(filepath)
            file_data = await self._sandbox.download_file(filepath)
            if file:
                async with self._uow:
                    await self._uow.session.remove_file(self._session_id,file.filepath)
            filename  =filepath.split("/")[-1]
            upload_file = UploadFile(file=file_data,filename=filename,size=self._get_stream_size(file_data))

            # 上传到文件存储桶
            file = await self._file_storage.upload_file(upload_file)
            file.filepath = filepath
            async with self._uow:
                await self._uow.session.add_file(self._session_id,file)
            return file
            

        except Exception as e:
            logger.exception(f"AgentTaskRunner同步消息附件到文件存储桶失败")

    async def _sync_message_attachments_to_storage(self,event:MessageEvent)->None:
        attachments:List[File] = []
        try:
            if event.attachments:
                for attachment in event.attachments:
                    file = await self._sync_file_to_storage(attachment.filepath)
                    if file:
                        attachments.append(file)

        except Exception as e:
            logger.exception(f"AgentTaskRunner同步消息附件到存储桶失败")

    async def _get_browser_screenshot(self)->str:
        screentshot = await self._browser.screenshot()
        file = await self._file_storage.upload_file(UploadFile(
            file = io.BytesIO(screentshot),
            filename=f"{str(uuid.uuid4())}"
        ))
        return file.id

    async def _handle_tool_event(self,event:ToolEvent)->None:
        try:
            if event.status == ToolEventStatus.CALLED:
                if event.tool_name == "browser":
                    event.tool_content = BrowserToolContent(
                        screenshot=await self._get_browser_screenshot(),
                    )
                elif event.tool_name == "search":
                    search_results:ToolResult[SearchResult] = event.function_result
                    logger.info(f"搜索工具结果:{search_results}")
                    event.tool_content = SearchToolContent(results=search_results.data.results)
                elif event.tool_name =="shell":
                    if "session_id" in event.function_args:
                        shell_result = await self._sandbox.read_shell_output(event.function_args["session_id"],console=True)
                        event.tool_content = ShellToolContent(console=shell_result.data.get("console_records"))
                    else:
                        event.tool_content = ShellToolContent(console="(No console)")
                elif event.tool_name == "file":
                    if "filepath" in event.function_args:
                        filepath = event.function_args["filepath"]
                        file_read_result = await self._sandbox.read_file(filepath)
                        file_content:str = file_read_result.data.get("content","")
                        event.tool_content = FileToolContent(content=file_content)
                        await self._sync_file_to_storage(filepath)
                    else:
                        event.tool_content = FileToolContent(content="(No Content)")
                elif event.tool_name in ["mcp","a2a"]:
                    logger.info(f"处理mcp/a2a工具事件,function_result:{event.function_result}")
                    if event.function_result:
                        if hasattr(event.function_result,"data") and event.function_result.data:
                            event.tool_content = McpToolContent(result=event.function_result.data) \
                            if event.tool_name == "mcp" \
                            else A2AToolContent(a2a_result=event.function_result.data)
                        elif hasattr(event.function_result,"success") and event.function_result.success:
                            # mcp调用正常，但是吴工具调用结果
                            logger.info(f"mcp/a2a工具调用成功，但是吴结果:{event.function_result}")
                            result_data = event.function_result.model_dump() \
                                    if hasattr(event.function_result,"model_dump") \
                                    else str(event.function_result)
                            event.tool_content = McpToolContent(result_data) if event.tool_name == "mcp" else A2AToolContent(result_data)
                        else:
                            logger.info(f"mcp/a2a工具记过:{event.function_result}")
                            event.tool_content = McpToolContent(str(event.function_result)) if event.tool_name=="mcp" else A2AToolContent(str(event.function_result))
                    else:
                        logger.warning(f"未发现mcp/a2a工具调用结果")
                        event.tool_content = McpToolContent("MCP工具无可用结果") if event.tool_name=="mcp" else A2AToolContent("A2A工具无可用结果")

                            
        except Exception as e:
            logger.exception(f"AgentTaskRunner生成工具内容失败:{str(e)}")

    async def _run_flow(self,message:Message)->AsyncGenerator[BaseEvent,None]:
        if not message.message:
            logger.warning(f"AgenttaskRunner接收了一条空消息")
            yield ErrorEvent(error="空消息错误")
            return
        async for event in self._flow.invoke(message):
            if isinstance(event,ToolEvent):
                await self._handle_tool_event(event)
            elif isinstance(event,MessageEvent):
                #
                await self._sync_message_attachments_to_storage(event)
            yield event

    async def invoke(self,task:Task)->None:
        """根据传递的任务处理agent消息列表队列运行agent流"""
        try:
            # 确保沙箱,mcp,a2a初始化完成
            await self._sandbox.ensure_sandbox()
            await self._mcp_tool.initialize(self._mcp_config)
            await self._a2a_tool.intialize(self._a2a_config)

            # 循环读取任务中的消息队列
            while not await task.input_stream.is_empty():
                event = await self._pop_event(task)
                message = ""

                if isinstance(event,MessageEvent):
                    message = event.message or ""
                    await self._sync_message_attachments_to_sandbox(event)

                message_obj = Message(
                    message = message,
                    attachments = [attachment.filepath for attachment in event.attachments]
                )
                async for event in self._run_flow(message_obj):
                    await self._put_and_add_event(task,event)

                    if isinstance(event,TitleEvent):
                        async with self._uow:
                            await self._uow.session.update_title(self._session_id,event.title)
                    elif isinstance(event,MessageEvent):
                        # 更新消息并新增未读消息数
                        async with self._uow:
                            await self._uow.session.update_latest_message(
                            self._session_id,
                            event.message,
                            event.created_at
                        )
                        async with self._uow:
                            await self._uow.session.increment_unread_message_count(self._session_id)
                    elif isinstance(event,WaitEvent):
                        async with self._uow:
                            await self._uow.session.update_status(self._session_id,SessionStatus.WAITING)
                        return
                    # 取出消息后，还有消息，说明用户传递了新消息，需要退出流去重新执行
                    if not await task.input_stream.is_empty():
                        break
                async with self._uow:
                    await self._uow.session.update_status(self._session_id,SessionStatus.COMPLETED)
        except asyncio.CancelledError:
            logger.info("AgentTaskRunner任务运行取消")
            await self._put_and_add_event(task,DoneEvent())
            async with self._uow:
                await self._uow.session.update_status(self._session_id,SessionStatus.COMPLETED)
            raise
        except Exception as e:
            # 记录日志并网任务队列/消息队列中写入异常事件并更新会话状态
            logger.exception(f"AgentTaskRunner运行出错:{str(e)}")
            await self._put_and_add_event(task,ErrorEvent(error=f"AgentTaskRunner出错:{str(e)}"))
            async with self._uow:
                await self._uow.session.update_status(self._session_id,SessionStatus.COMPLETED)


    async def destory(self)->None:
        logger.info(f"开始清楚销毁AgentTaskRunner资源")
        if self._sandbox:
            self._sandbox.destory()
        if self._mcp_tool:
            self._mcp_tool.cleanup()
        if self._a2a_tool:
            self._a2a_tool.manager.clearup()


    async def on_done(self,task:Task)->None:
        logger.info("AgentRunner任务执行结束")