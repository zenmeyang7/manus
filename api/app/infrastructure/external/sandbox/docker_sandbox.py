import asyncio
import io
import logging
import socket
from typing import BinaryIO, Optional, Self
import uuid

from app.application.errors.exceptions import BadRequestError
from app.domain.externals.browser import Browser
from app.domain.models.tool_result import ToolResult
from app.infrastructure.external.browser.playwright_browser import PlaywrightBrowser
from core.config import get_settings
from async_lru import alru_cache
import docker
from docker.models.resource import Model
import httpx 
logger = logging.getLogger(__name__)

from app.domain.externals.sandbox import Sandbox

class DockerSandbox(Sandbox):
    def __init__(
            self,
            ip:Optional[str] = None,
            container_name:Optional[str]=None,
            ports:Optional[dict[str,int]] = None
    )->None:
        # 沙箱地址一般是本机或容器网络地址，禁用环境代理，避免请求被系统HTTP代理(如127.0.0.1:7890)转发导致502
        self.client = httpx.AsyncClient(timeout=600,trust_env=False)
        host = ip or "127.0.0.1"
        self._ip=host
        self._container_name = container_name
        # ports 用于 Docker Desktop 场景：容器端口通过随机宿主机端口暴露
        self._ports = {"api":8080,"vnc":5901,"cdp":9222,**(ports or {})}
        self._base_url = f"http://{host}:{self._ports['api']}" # 挂载到不同ip地址的端口号上
        self._vnc_url = f"ws://{host}:{self._ports['vnc']}"
        self._cdp_url = f"http://{host}:{self._ports['cdp']}"

    @property
    def id(self)->str:
        if not self._container_name: 
            return "sandbox"
        return self._container_name

    @property
    def vnc_url(self)->str:
        return self._vnc_url

    @property
    def cdp_url(self)->str:
        return self._cdp_url

    @classmethod
    @alru_cache(maxsize=128,typed=True)
    async def _resolve_hostname_to_ip(cls,hostname:str)->Optional[str]:
        # 将主机名字解析为ip
        try:
            try:
                socket.inet_pton(socket.AF_INET,hostname)
                return hostname
            except OSError:
                pass

            addr_info = socket.getaddrinfo(hostname,None,family=socket.AF_INET)

            if addr_info and len(addr_info)>0:
                return addr_info[0][4][0]
            return None
        except Exception as e:
            logger.error(f"解析Docker容器主机地址{hostname}失败:{str(e)}")
            return None

    @classmethod
    def _get_container_ip(cls,container:Model)->Optional[str]:
        """根据传递的容器获取ip信息（新版 Docker Engine 已移除顶层 IPAddress 字段）"""
        network_settings = container.attrs.get("NetworkSettings") or {}
        ip_address = network_settings.get("IPAddress")

        if not ip_address:
            for network_config in (network_settings.get("Networks") or {}).values():
                ip_address = (network_config or {}).get("IPAddress")
                if ip_address:
                    break
        return ip_address

    @classmethod
    def _get_published_ports(cls, container:Model) -> Optional[dict[str,int]]:
        """读取容器端口映射；Docker Desktop(Windows/macOS) 下宿主机无法直接访问容器网桥 IP"""
        ports = (container.attrs.get("NetworkSettings") or {}).get("Ports") or {}
        mapping:dict[str,int] = {}
        for container_port,name in (("8080/tcp","api"),("5901/tcp","vnc"),("9222/tcp","cdp")):
            for binding in ports.get(container_port) or []:
                host_port = (binding or {}).get("HostPort")
                if host_port:
                    mapping[name] = int(host_port)
                    break
            if name not in mapping:
                return None
        return mapping

    @classmethod
    def _from_container(cls, container:Model, container_name:str) -> Self:
        """优先使用宿主机端口映射构建沙箱地址，否则回退到容器 IP"""
        published_ports = cls._get_published_ports(container)
        if published_ports:
            host = get_settings().sandbox_host or "127.0.0.1"
            return DockerSandbox(ip=host, container_name=container_name, ports=published_ports)

        ip_address = cls._get_container_ip(container)
        if not ip_address:
            raise RuntimeError("无法获取沙箱容器的 IP 地址或端口映射")
        return DockerSandbox(ip=ip_address, container_name=container_name)

    @classmethod
    def _create_task(cls) -> Self:
        #创建一个新容器
        settings = get_settings()
        image = settings.sandbox_image
        name_prefix = settings.sandbox_name_prefix
        container_name = f"{name_prefix}-{str(uuid.uuid4())[:8]}"

        try:
            docker_client = docker.from_env()
            container_config = {
                "image":image,
                "name":container_name,
                "detach":True,
                "remove":True,
                "environment":{
                    # 沙箱服务读取的环境变量名为SERVER_TIMEOUT_MINUTES，对应沙箱自身定时关机的超时时间
                    "SERVER_TIMEOUT_MINUTES":settings.sandbox_ttl_minutes,
                    "CHROME_ARGS":settings.sandbox_chrome_args,
                    "HTTPS_PROXY":settings.sandbox_https_proxy,
                    "HTTP_PROXY":settings.sandbox_http_proxy,
                    "NO_PROXY":settings.sandbox_no_proxy
                },
                # 不指定宿主机端口，由 Docker 随机分配，避免多个沙箱端口冲突
                "ports":{
                    "8080/tcp":None,
                    "5900/tcp":None,
                    "5901/tcp":None,
                    "9222/tcp":None
                }
            }
            if settings.sandbox_network:
                container_config["network"] = settings.sandbox_network

            container = docker_client.containers.run(**container_config)

            container.reload()
            return cls._from_container(container, container_name)

        except Exception as e:
            logger.error(f"创建docker沙箱容器失败:{str(e)}")
            raise BadRequestError(f"创建docker沙箱容器失败:{str(e)}")

    @classmethod
    async def create(cls)->Self:
        return await cls._create()

    @classmethod
    async def _create(cls)->Self:
        settings = get_settings()

        # 判断是否使用现成的沙箱
        if settings.sandbox_address:
            ip = await cls._resolve_hostname_to_ip(settings.sandbox_address)
            return DockerSandbox(
                ip=ip,
            )

        return await asyncio.to_thread(cls._create_task)

    async def destory(self)->bool:
        try:
            if self.client:
                await self.client.aclose()

            if self._container_name:
                docker_client = docker.from_env()
                docker_client.containers.get(self._container_name).remove(force=True)
            return True
        except Exception as e:
            logger.error(f"销毁docker沙箱{self._container_name}失败:{str(e)}")
            return False

    @classmethod
    @alru_cache
    async def get(cls,id:str)->Self:
        settings = get_settings()
        if settings.sandbox_address:
            ip = await cls._resolve_hostname_to_ip(settings.sandbox_address)
            return DockerSandbox(ip=ip,container_name=id)
        docker_client = docker.from_env()
        container = docker_client.containers.get(id)
        container.reload()
        return cls._from_container(container, id)

    async def get_browser(self)->Browser:
        return PlaywrightBrowser(self._cdp_url)

    async def ensure_sandbox(self)->None:
        max_retries = 30
        retry_interval =2

        for attempt in range(max_retries):
            try:
                response = await self.client.get(f"{self._base_url}/api/supervisor/status")
                response.raise_for_status()
                tool_result = ToolResult.from_sandbox(**response.json())
                if not tool_result.success:
                    logger.warning(f"supervisor进程监控失败:{tool_result.message}")
                    await asyncio.sleep(retry_interval)
                    continue
                services = tool_result.data or []
                if not services:
                    logger.warning(f"进程中未发现任何服务")
                    await asyncio.sleep(retry_interval)
                    continue
                all_running =True
                non_running_services = []
                for service in services:
                    service_name = service.get("name","unknown")
                    state_name = service.get("statename") or service.get("state_name") or service.get("status_name") or ""
                    if state_name != "RUNNING":
                        all_running = False
                        non_running_services.append(f"{service_name}({state_name})")

                if all_running:
                    logger.info("supervisor服务所有运行正常")
                    return
                else:
                    logger.info(f"正在等待supervisor进程服务运行,还未运行")
                    await asyncio.sleep(retry_interval)
            except Exception as e:
                logger.warning(f"无法确认Sandbox Supervisor进程状态:{str(e)}")
                await asyncio.sleep(retry_interval)

        logger.error(f"经过{max_retries}次尝试后仍无法确认Sandbox状态")
        raise Exception(f"经过{max_retries}次尝试后仍无法确认Sandbox状态")

    async def read_file(self,
                        filepath, 
                        start_line = None,
                        end_line = None, 
                        sudo = False, 
                        max_length = 10000)->ToolResult:
        response = await self.client.post(
            url=f"{self._base_url}/api/file/read-file",
            json={
                "filepath":filepath,
                "start_line":start_line,
                "end_line":end_line,
                "sudo":sudo,
                "max_length":max_length
            }
        )
        return ToolResult.from_sandbox(**response.json())

    async def write_file(self,
                            filepath, 
                            content:str,
                            append:bool=False,
                            leading_newline:bool = False,
                            trailing_newline:bool = False)->ToolResult:
            response = await self.client.post(
                url=f"{self._base_url}/api/file/write-file",
                json={
                    "filepath":filepath,
                    "content":content,
                    "append":append,
                    "leading_newline":leading_newline,
                    "trailing_newline":trailing_newline
                }
            )
            return ToolResult.from_sandbox(**response.json())

    async def replace_file(self,
            filepath:str,
            old_str:str,
            new_str:str,
            sudo:bool = False)->ToolResult:
            payload = {
                "filepath":filepath,
                "old_str":old_str,
                "new_str":new_str,
                "sudo":sudo
            }
            # 旧版镜像为 /replace_file，新版本源码为 /replace-file
            response = await self.client.post(
                url=f"{self._base_url}/api/file/replace_file",
                json=payload
            )
            if response.status_code == 404:
                response = await self.client.post(
                    url=f"{self._base_url}/api/file/replace-file",
                    json=payload
                )
            return ToolResult.from_sandbox(**response.json())

    async def replace_in_file(self, filepath:str, old_str:str, new_str:str, sudo:bool = False)->ToolResult:
        return await self.replace_file(filepath, old_str, new_str, sudo)

    async def search_file(
            self,
            filepath:str,
            regex:str,
            sudo:bool = False
    )->ToolResult:
        response = await self.client.post(
                        url=f"{self._base_url}/api/file/search-file",
                        json={
                            "filepath":filepath,
                            "regex":regex,
                            "sudo":sudo
                        }
                    )
        return ToolResult.from_sandbox(**response.json())

    async def find_file(
                self,
                dir_path:str,
                glob_pattern:str
        )->ToolResult:
            response = await self.client.post(
                            url=f"{self._base_url}/api/file/find-file",
                            json={
                                "dir_path":dir_path,
                                "glob_pattern":glob_pattern
                            }
                        )
            return ToolResult.from_sandbox(**response.json())

    async def find_files(self, dir_path:str, glob_pattern:str)->ToolResult:
        return await self.find_file(dir_path, glob_pattern)

    async def list_files(
            self,
            dir_path:str
    )->ToolResult:
        response = await self.client.post(
                                    url=f"{self._base_url}/api/file/list-file",
                                    json={
                                        "dir_path":dir_path,
                                    }
                                )
        return ToolResult.from_sandbox(**response.json())

    async def check_files_exists(
                self,
                filepath:str
        )->ToolResult:
            response = await self.client.post(
                                        url=f"{self._base_url}/api/file/check-file-exists",
                                        json={
                                            "filepath":filepath,
                                        }
                                    )
            return ToolResult.from_sandbox(**response.json())

    async def check_file_exists(self, filepath:str)->ToolResult:
        return await self.check_files_exists(filepath)

    
    async def delete_files(
                self,
                filepath:str
        )->ToolResult:
            response = await self.client.post(
                                        url=f"{self._base_url}/api/file/delete-file",
                                        json={
                                            "filepath":filepath,
                                        }
                                    )
            return ToolResult.from_sandbox(**response.json())

    async def delete_file(self, filepath:str)->ToolResult:
        return await self.delete_files(filepath)

    async def upload_file(
                self,
                file_data:BinaryIO,
                filepath:str,
                filename:str = None
        )->ToolResult:
            files = {"file":(filename or "upload",file_data,"application/octet-stream")}
            data = {"filepath":filepath}
            response = await self.client.post(
                                        url=f"{self._base_url}/api/file/upload-file",
                                        files=files,
                                        data=data
                                    )
            return ToolResult.from_sandbox(**response.json())

    async def download_file(
                self,
                filepath:str
        )->ToolResult:
            response = await self.client.get(
                                        url=f"{self._base_url}/api/file/download-file",
                                        params={"filepath":filepath}
                                    )
            response.raise_for_status()
            return io.BytesIO(response.content)

    async def exec_command(self, session_id, exec_dir, command):
        response = await self.client.post(
             url=f"{self._base_url}/api/shell/exec-command",
            json={
                "session_id":session_id,
                "exec_dir":exec_dir,
                "command":command
                }
        )
        return ToolResult.from_sandbox(**response.json())

    async def view_shell(self, session_id, console:bool=False):
            payload = {"session_id":session_id,"console":console}
            # 不同版本的沙箱镜像路径不同：旧镜像为 /view/shell，新版本为 /view-shell
            response = await self.client.post(
                 url=f"{self._base_url}/api/shell/view/shell",
                json=payload
            )
            if response.status_code == 404:
                response = await self.client.post(
                     url=f"{self._base_url}/api/shell/view-shell",
                    json=payload
                )
            return ToolResult.from_sandbox(**response.json())

    async def read_shell_output(self, session_id, console:bool=False):
        return await self.view_shell(session_id, console)

    async def write_to_process(self, session_id, input_text:str,press_key:bool=True):
            response = await self.client.post(
                 url=f"{self._base_url}/api/shell/write-to-process",
                json={
                    "session_id":session_id,
                    "input_text":input_text,
                    # 沙箱接口把 press_key 声明为字符串，这里发送 "true" 以通过校验
                    "press_key":"true" if press_key else "false"
                    }
            )
            return ToolResult.from_sandbox(**response.json())

    async def write_shell_input(self, session_id, input:str, press_key:bool=True):
        return await self.write_to_process(session_id, input, press_key)

    async def wait_for_process(self, session_id, seconds:Optional[int]=None):
            response = await self.client.post(
                 url=f"{self._base_url}/api/shell/wait-for-process",
                json={
                    "session_id":session_id,
                    "seconds":seconds
                    }
            )
            return ToolResult.from_sandbox(**response.json())

    async def wait_process(self, session_id, seconds:Optional[int]=None):
        return await self.wait_for_process(session_id, seconds)

    
    async def kill_process(self, session_id):
            response = await self.client.post(
                 url=f"{self._base_url}/api/shell/kill-process",
                json={
                    "session_id":session_id,
                    }
            )
            return ToolResult.from_sandbox(**response.json())
    