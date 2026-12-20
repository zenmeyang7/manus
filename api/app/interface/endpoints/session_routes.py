import asyncio
from typing import AsyncGenerator, Dict, Optional

import websockets
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sse_starlette import EventSourceResponse, ServerSentEvent

from app.application.service.agent_service import AgentService
from app.application.service.session_service import SessionService
from app.interface.schemas import Response
from app.interface.schemas.event import EventMapper
from app.interface.schemas.session import (ChatRequest,
 FileReadResponse,
 FileReadRequst,
   GetSessionFileResponse,
   CreateSessionResponse, 
   ListSessionItem,
   ListSessionResponse,
   GetSessionResponse,
   ShellReadRequest,
   ShellReadResponse)
from app.interface.service_dependencies import get_agent_service, get_session_server
from app.application.errors.exceptions import NotFoundError

import logging
logger = logging.getLogger(__name__)

session_router = APIRouter(prefix='/sessions',tags=["会话模块"])

SESSION_SLEEP_INTERVAL = 5


def _websocket_close_reason(message: str) -> str:
    """WebSocket 关闭原因不能超过 123 字节，截断过长的异常信息避免协议错误"""
    return message.encode("utf-8")[:120].decode("utf-8", "ignore")

@session_router.post(
    path = "",
    response_model = Response[CreateSessionResponse],
    summary="创建一个任务会话",
    description="创建一个空白的新任务会话"
)
async def create_session(
    session_service:SessionService = Depends(get_session_server)
)->Response[CreateSessionResponse]:
    session = await session_service.create_session()
    return Response.success(
        msg="创建会话成功",
        data=CreateSessionResponse(session_id=session.id)
    )

@session_router.post(
        path="/stream",
        summary="流式获取所有会话基础信息列表",
        description="间隔指定事件流式获取所有会话基础信息列表"
)
async def stream_sessions(
    session_service:SessionService = Depends(get_session_server)
)->EventSourceResponse:
    """间隔指定事件流式获取所有会话基础列表"""
    async def event_generator()->AsyncGenerator[ServerSentEvent,None]:
        #定义一个异步迭代器获取所有会话基础信息列表

        sessions = await session_service.get_all_sessions()
        session_items=[
            ListSessionItem(
                        session_id=session.id,
                        title=session.title,
                        latest_message=session.latest_message,
                        latest_message_at=session.latest_message_at,
                        status=session.status,
                        unread_message_count=session.unread_message_count
                    )
                    for session in sessions
        ]
        yield ServerSentEvent(
            event="sessions",
            data=ListSessionResponse(sessions=session_items).model_dump_json()
        )
        await asyncio.sleep(SESSION_SLEEP_INTERVAL)
    return EventSourceResponse(event_generator())



@session_router.get(
    path="",
    response_model=Response[ListSessionResponse],
    summary="获取会话列表基础信息",
    description="获取manus项目中所有任务会话基础信息列表"
)
async def get_all_sessions(
    session_service:SessionService = Depends(get_session_server)
)->Response[ListSessionResponse]:
    sessions = await session_service.get_all_sessions()
    session_items = [
        ListSessionItem(
            session_id=session.id,
            title=session.title,
            latest_message=session.latest_message,
            latest_message_at=session.latest_message_at,
            status=session.status,
            unread_message_count=session.unread_message_count
        )
        for session in sessions
    ]
    return Response.success(
        msg="获取会话信息成功",
        data=ListSessionResponse(sessions=session_items)
    )

@session_router.post(
    path="/{session_id}/clear-unread-message-count",
    response_model = Response[Optional[Dict]],
    summary="清楚指定任务会话未读消息数",
    description="清楚指定任务会话未读消息数"
)
async def clear_unread_message_count(
    session_id:str,
    session_service:SessionService = Depends(get_session_server)
)->Response[Optional[Dict]]:
    await session_service.clear_unread_message_count(session_id)
    return Response.success(
        msg="清楚未读消息成功"
    )

@session_router.post(
    path="/{session_id}/delet-session",
    response_model = Response[Optional[Dict]],
    summary="根据传入会话id删除指定会话",
    description="根据传入会话id删除指定会话"
)
async def delete_session(
    session_id:str,
    session_service:SessionService = Depends(get_session_server)
)->Response[Optional[Dict]]:
    await session_service.delete_session(session_id)
    return Response.success(
        msg="删除消息成功"
    )   

@session_router.post(
    path="/{session_id}/chat",
    summary="向指定任务会话发起聊天请求",
    description="向指定任务会话发起请求"
)
async def chat(
    session_id:str,
    request:ChatRequest,
    agent_service:AgentService = Depends(get_agent_service)
)->EventSourceResponse:
    """根据传递的会话的id+chat请求数据向指定会话"""

    async def event_generator()->AsyncGenerator[ServerSentEvent,None]:
        """定义事件生成器，用于配合EventSourceResponse生成流式响应数据"""
        async for event in agent_service.chat(
            session_id=session_id,
            message=request.message,
            attachments = request.attachments,
            latest_event_id = request.event_id,
            timestamp = request.timestampt
        ):
            sse_event = EventMapper.event_to_sse_event(event)
            if sse_event:
                yield ServerSentEvent(
                    event=sse_event.event,
                    data=sse_event.data.model_dump_json()
                )
    return EventSourceResponse(event_generator())

@session_router.get(
    path="/{session_id}",
    response_model=Response[GetSessionResponse],
    summary="获取指定的会话消息",
    description="获取会话消息"
)
async def get_session_information(
    session_id:str,
    session_service:SessionService = Depends(get_session_server)
)->Response[GetSessionResponse]:
    session = await session_service.get_session(session_id)
    if not session:
        raise NotFoundError(f"该会话不存在，请核实后重试")
    return Response.success(
        msg="获取会话成功",
        data=GetSessionResponse(
            session_id=session_id,
            title=session.title,
            status=session.status,
            events=EventMapper.events_to_sse_events(session.events),
        )
    )

@session_router.post(
    path="/{session_id}/stop",
    response_model=Response[Optional[Dict]],
    summary="停止指定任务会话",
    description="根据传递的指定会话id停止对应任务会话"
)
async def stop_session(
    session_id:str,
    agent_service:AgentService = Depends(get_agent_service),
)->Response[Dict]:
    await agent_service.stop_session(session_id)
    return Response.success(msg="停止任务会话成功")

@session_router.get(
    path="/{session_id}/files",
    response_model=Response[GetSessionFileResponse],
    summary="获取指定任务会话文件列表信息",
    description="获取指定任务会话文件列表"
)
async def get_session_files(
    session_id:str,
    session_service:SessionService = Depends(get_session_server)
)->Response[GetSessionFileResponse]:
    files =await session_service.get_session_files(session_id)
    return Response.success(
        msg="获取会话文件列表成功",
        data = GetSessionFileResponse(files=files)
    )

@session_router.post(
    path="/{session_id}/file",
    response_model=Response[FileReadResponse],
    summary="查看会话沙箱中指定文件内容",
    description="根据传递的会话id+文件路径查看沙箱文件的内容信息"
) 
async def read_file(
    session_id:str,
    request:FileReadRequst,
    session_service:SessionService = Depends(get_session_server),
)->Response[FileReadResponse]:
    filedata = await session_service.read_file(session_id,request.filepath)
    return Response.success(
        msg="读取文件内容成功",
        data = filedata
    )

@session_router.post(
    path="/{session_id}/shell",
    response_model=Response[ShellReadResponse],
    summary="查看会话的shell内容输出",
    description="传递指定会话id与shell会话标识，查看shell内容输出"
)
async def read_shell_output(
    session_id:str,
    request:ShellReadRequest,
    session_service:SessionService = Depends(get_session_server),
)->Response[ShellReadResponse]:
    result = await session_service.read_shell_output(session_id,request.shell_session_id)
    return Response.success(
        msg="读取shell内容成功",
        data=result
    )

@session_router.websocket(
    path="/{session_id}/vnc"
)
async def vnc_websocket(
    websocket:WebSocket,
    session_id:str,
    session_service:SessionService = Depends(get_session_server),
)->None:
    # vnc websocket端点，用于简历与沙箱环境vnc连接,并双向转发数据

    # 从客户端vnc接收子协议
    ptotocol_str = websocket.headers.get("sec-websocket-protocol","") 
    protocols = [p.strip() for p in ptotocol_str.split(",")]
    selected_protocol = None
    if "binary" in protocols:
        selected_protocol = "binary"
    elif "base64" in protocols:
        selected_protocol = "base64"

    await websocket.accept(subprotocol=selected_protocol)

    try:
        sandbox_vnc_url = await session_service.get_vnc_url(session_id)
        async with websockets.connect(sandbox_vnc_url, max_size=None) as sandbox_ws:
            async def forward_to_sandbox():
                try:
                    while True:
                        data = await websocket.receive_bytes()
                        await sandbox_ws.send(data)
                except WebSocketDisconnect:
                    logger.info("web连接中断")
                except Exception as e:
                    logger.error(f"forward_to_sandbox出错:{str(e)}")

            async def forward_from_sandbox():
                try:
                    while True:
                        data = await sandbox_ws.recv()
                        await websocket.send_bytes(data)
                except Exception as e:
                    logger.error(f"forward_from_sandbox出错:{str(e)}")

            forward_task1 = asyncio.create_task(forward_to_sandbox())
            forward_task2 = asyncio.create_task(forward_from_sandbox())
            done,pending = await asyncio.wait(
                [forward_task1,forward_task2],
                return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
    except ConnectionError as connection_e:
        await websocket.close(code=1011,reason=_websocket_close_reason(f"连接沙箱环境失败:{str(connection_e)}"))
    except Exception as e:
        await websocket.close(code=1011,reason=_websocket_close_reason(f"websocket异常:{str(e)}"))