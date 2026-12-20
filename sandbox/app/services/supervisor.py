import asyncio
import http.client
import logging
import datetime
import socket
import threading
from typing import Any, List
import xmlrpc.client 

from app.interface.errors.exceptions import BadRequestException,AppException
from app.models.supervisor import ProcessInfo, SupervisorActionResult
from app.core.config import get_settings
logger = logging.getLogger(__name__)

class UnixStreamHTTPConnection(http.client.HTTPConnection):
    def __init__(self,host:str,socket_path:str,timeout=None)->None:
        http.client.HTTPConnection.__init__(self,host,timeout)
        self.socket_path = socket_path

    def connect(self)->None:
        "重写连接方法，欺骗xml-rpc库让其认为自己在进行网络连接"
        self.sock= socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.connect(self.socket_path)

class UnixStreamTransport(xmlrpc.client.Transport):
    def __init__(self,socket_path:str):
        xmlrpc.client.Transport.__init__(self)
        self.socket_path = socket_path

    def make_connection(self,host)->http.client.HTTPConnection:
        # 重写HTTPConnection 
        return UnixStreamHTTPConnection(host,self.socket_path)

class SupervisorService:
    def __init__(self)->None:
        self.rpc_url = "/tmp/supervisor.sock"
        self._connect_rpc()

        settings = get_settings()
        self.timeout_active = settings.server_timeout_minutes is not None
        self.shutdown_task = None
        self.shutdown_time = None
        self._expand_enabled = True # 是否自动保活

        # 检测是否配置了自动销毁
        if settings.server_timeout_minutes is not None:
            shutdown_time = datetime.datetime.now() + datetime.timedelta(minutes=settings.server_timeout_minutes)
            self._setup_timer(shutdown_time)

    @property
    def expand_enabled(self)->bool:
        return self._expand_enabled

    def enable_expand(self)->None:
        self._expand_enabled = True

    def disabled_expand(self)->None:
        self._expand_enabled = False

    def _setup_timer(self,minutes:int)->None:
        # 检测当前是否存在销毁任务，如果存在，则先取消
        if self.shutdown_task:
            try:
                self.shutdown_task.cancel()
            except Exception as e:
                logger.warning(f"取消shutdown任务失败:{str(e)}")

        async def shutdown_after_timeout():
            await asyncio.sleep(minutes * 60)
            await self.shutdown()

        try:
            loop = asyncio.get_event_loop()
            self.shutdown_task=loop.create_task(shutdown_after_timeout())
        except Exception as e:
            if hasattr(self,"shutdown_timer") and self.shutdown_timer:
                self.shutdown_timer.cancel()
            self.shutdown_timer = threading.Timer(
                minutes*60,
                lambda:asyncio.run(self.shutdown())
            )
            self.shutdown_timer.daemon = True
            self.shutdown_timer.start()

    def _connect_rpc(self)->None:
        try:
            self.server = xmlrpc.client.ServerProxy(
                "http://localhost",
                transport=UnixStreamTransport(self.rpc_url)
            )
        except Exception as e:
            logger.error(f"连接supervisor服务失败:{str(e)}")
            raise BadRequestException(f"连接supervisor服务失败:{str(e)}")

    @classmethod
    async def _call_rpc(cls,method,*args)->Any:
        try:
            return await asyncio.to_thread(method,*args)
        except Exception as e:
            logger.error(f"rpc方法调用失败:{str(e)}")
            raise BadRequestException(f"rpc方法调用失败:{str(e)}")

    async def get_all_processes(self)->List[ProcessInfo]:
        try:
            processes = await self._call_rpc(self.server.supervisor.getAllProcessInfo)
            return [ProcessInfo(**process) for process in processes]
        except Exception as e:
            logger.error(f"获取进程信息失败:{str(e)}")
            raise AppException(f"获取进程信息失败:{str(e)}")

    async def stop_all_process(self)->SupervisorActionResult:
        try:
            result = await self._call_rpc(self.server.supervisor.stopAllProcesses)
            return SupervisorActionResult(
                status="stopped",
                result=result
            )
        except Exception as e:
            logger.error(f"停止supervisor所有进程服务器失败:{str(e)}")
            raise AppException(f"停止supervisor所有进程服务器失败:{str(e)}")

    async def shutdown(self)->SupervisorActionResult:
        try:
            result = await self._call_rpc(self.server.supervisor.shutdown)
            return SupervisorActionResult(
                status="shutdown",
                result=result
            )
        except Exception as e:
            logger.error(f"关闭supervisor服务失败:{str(e)}")
            raise AppException(f"关闭supervisor服务失败:{str(e)}")
        
    async def restart(self)->SupervisorActionResult:
        try:
            stop_result = await self._call_rpc(self.server.supervisor.stopAllProcesses)
            start_result = await self._call_rpc(self.server.supervisor.startAllProcesses)
            return SupervisorActionResult(
                status="restarted",
                stop_result=stop_result,
                start_result=start_result
            )
        except Exception as e:
            logger.error(f"停止supervisor所有进程服务器失败:{str(e)}")
            raise AppException(f"停止supervisor所有进程服务器失败:{str(e)}")