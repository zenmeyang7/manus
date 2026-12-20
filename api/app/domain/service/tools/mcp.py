from contextlib import AsyncExitStack
from typing import Any, Dict, List, Optional
from mcp import Client, ClientSession, StdioServerParameters, Tool, os, stdio_client

from app.domain.models.app_config import MCPConfig, MCPServerConfig, MCPTransport
from .base import BaseTool
import logging

from app.domain.models.tool_result import ToolResult
from app.application.errors.exceptions import is_retryable_error
logger = logging.getLogger(__name__)

class McpClientManager:
    def __init__(self,mcp_config:Optional[MCPConfig]=None)->None:
        self._mcp_config:MCPConfig = mcp_config
        self._exit_stack:AsyncExitStack = AsyncExitStack()
        self._clients:Dict[str,ClientSession] = {}
        self._tools:Dict[str,List[Tool]] = {}
        self._initailized:bool = False

    @property
    def tools(self)->Dict[str,List[Tool]]:
        return self._tools

    async def initialize(self)->None:
        if self._initailized:
            return
        try:
            await self._connect_mcp_servers()
            self._initailized=True
            logger.info("mcp服务加载成功")
        except Exception as e:
            logger.error(f"MCP客户端管理器加载失败:{str(e)}")
            raise

    async def _connect_mcp_servers(self)->None:
        for server_name,server_config in self._mcp_config.mcpServers.items():
            try:
                await self._connect_mcp_server(server_name,server_config)
            except Exception as e:
                logger.error(f"链接MCP服务器{server_name}出错:{str(e)}")

    async def _connect_mcp_server(self,server_name:str,mcp_config:MCPServerConfig):
        try:
            transport =  mcp_config.transport

            if transport == MCPTransport.STDIO:
                await self._connect_stdio_server(server_name,mcp_config)
            elif transport == MCPTransport.SSE:
                await self._connect_sse_server(server_name,mcp_config)
            elif transport == MCPTransport.STREAMABLE_HTTP:
                await self._connect_streamable_http_server(server_name,mcp_config)
        except Exception as e:
            logger.error(f"链接mcp服务器异常:{str(e)}")

    async def _connect_stdio_server(self,server_name:str,mcp_config:MCPServerConfig):
        command = mcp_config.command
        args = mcp_config.args
        env = mcp_config.env

        if not command:
            raise ValueError("连接stdio需要配置command命令")
        server_parameters = StdioServerParameters(
            command=command,
            args=args,
            env={**os.environ,**env}
        )

        try:
            # 使用异步上下文管理器创建传输协议
            stdio_transport = await self._exit_stack.enter_async_context(
                Client(server_parameters)
            )
            session = stdio_transport.session
            # 初始化MCP会话
            await session.initialize()
            self._clients[server_name] = session

            await self._cache_mcp_server_tools(server_name,session)
        except Exception as e:
            logger.error(f"连接stdio服务器失败")

    async def _connect_sse_server(self,server_name:str,mcp_config:MCPServerConfig):
        url = mcp_config.url
        
        if not url:
            raise ValueError("连接sse需要配置url")
        
        try:
            # 使用异步上下文管理器创建传输协议
            stdio_transport = await self._exit_stack.enter_async_context(
                        Client(url)
            )
            session = stdio_transport.session
            # 初始化MCP会话
            await session.initialize()
            self._clients[server_name] = session
        
            await self._cache_mcp_server_tools(server_name,session)
        except Exception as e:
            logger.error(f"连接sse服务器失败:{str(e)}")

    async def _connect_streamable_http_server(self,server_name:str,mcp_config:MCPServerConfig):
            url = mcp_config.url
            
            if not url:
                raise ValueError("连接stream-http需要配置url")
            
            try:
                # 使用异步上下文管理器创建传输协议
                stdio_transport = await self._exit_stack.enter_async_context(
                            Client(url)
                )
                session = stdio_transport.session
                # 初始化MCP会话
                await session.initialize()
                self._clients[server_name] = session
            
                await self._cache_mcp_server_tools(server_name,session)
            except Exception as e:
                logger.error(f"连接stream-http服务器失败:{str(e)}")

    async def _cache_mcp_server_tools(self,server_name:str,session:ClientSession):
        try:
            self._tools[server_name] = []
            tools_reponse = await session.list_tools()
            tools = tools_reponse.tools if tools_reponse else []
            self._tools = tools
        except Exception as e:
            logger.error(f"获取mcp的工具失败")
            self._tools[server_name] = []

    async def get_all_tools(self)->List[Dict[str,Any]]:
        all_tools = []
        for server_name,tools in self._tools.items():
            for tool in tools:
                if server_name.startswith("mcp_"):
                    tool.name = f"{server_name}_{tool.name}"
                else:
                    tool.name = f"mcp_{server_name}_{tool.name}"
                tool_schema = {
                    "type":"function",
                    "function":
                    {
                        "name":tool.name,
                        "description": f"[{server_name}{tool.description or tool.name}]",
                        "parameters":tool.input_schema,
                    }
                }
                all_tools.append(tool_schema)
        return all_tools

    async def invoke(self,tool_name:str,arguments:Dict[str,Any])->ToolResult:
        try:
            original_tool_name = None
            original_server_name =None
            for server_name in self._mcp_config.mcpServers.keys():
                expect_prefix = server_name if server_name.startswith("mcp_") else f"mcp_{server_name}"
                if tool_name.startswith(f"{expect_prefix}"):
                    original_server_name = server_name
                    original_tool_name = tool_name[len(expect_prefix)+1:]
            if not original_tool_name or not original_server_name:
                raise ModuleNotFoundError("没找到该工具")
            session = self._clients.get(original_server_name)
            if not session:
                return ToolResult(success=False,message="未配置对应的连接,检查石佛偶配置了transport")
            result = await session.call_tool(original_tool_name,arguments)
            if result:
                content = []
                if hasattr(result,"content") and result.content:
                    for item in result.content:
                        if hasattr(item,"text"):
                            content.append(item.text)
                        else:
                            content.append(str(item))
                return ToolResult(success=True,message=f"{tool_name}工具调用成功",data="\n".join(content) if content else "工具执行成功")
            else:
                return ToolResult(success=True,message=f"{tool_name}工具调用成功")
        except Exception as e:
            logger.error(f"调用MCP工具{tool_name}出错:{str(e)}",exc_info=True)
            if is_retryable_error(e):
                # 连接失败/超时等暂时性错误交给智能体重试
                raise
            return ToolResult(success=False,message=f"调用MCP工具{tool_name}出错:{str(e)}")

    async def cleaup(self)->None:
        await self._exit_stack.aclose()
        self._clients.clear()
        self._tools.clear() 
        self._initailized = False

class MCPTool(BaseTool):
    name:str = "mcp"
    def __init__(self)->None:
        super().__init__()
        self._initialized = False
        self._tools = []
        self._manager:McpClientManager

    async def initialize(self,mcp_config:Optional[MCPConfig] = None) -> None:
        if not self._initialized:
            self._manager = McpClientManager(mcp_config=mcp_config)
            await self._manager.initialize()
            self._tools = await self._manager.get_all_tools()
            self._initialized = True

    def get_tools(self) -> List[Dict[str,Any]]:
        return self._tools

    def has_tool(self,tool_name) -> bool:
        for tool in self._tools:
            if tool["function"]["name"] == tool_name:
                return True

        return False

    async def invoke(self,tool_name:str,**kwargs) -> ToolResult:
        if self.has_tool(tool_name):
            return await self._manager.invoke(tool_name,kwargs)
        else:
            return ToolResult(success=False,message="没找到对应的工具")

    async def cleanup(self)->None:
        if self._manager:
            await self._manager.cleaup()

