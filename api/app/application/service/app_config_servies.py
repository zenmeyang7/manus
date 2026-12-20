from typing import List
import uuid

from app.domain.repositories.app_config_repositories import Appconfigrepository
from app.domain.models.app_config import A2AServerConfig, AppConfig,LLMConfig,AgentConfig,MCPConfig,A2AConfig
from app.domain.service.tools.mcp import McpClientManager
from app.domain.service.tools.a2a import A2AClientManager
from app.interface.schemas.app_config import ListMCPServerItem,ListA2AServerItem
from app.application.errors.exceptions import NotFoundError
class Appconfigserveis:
    def __init__(self,app_repo:Appconfigrepository):
        self.app_repo = app_repo

    async def _load_app_config(self)-> AppConfig:
        return self.app_repo.load()

    async def get_llm_config(self) -> LLMConfig:
        return (await self._load_app_config()).llm_config

    async def update_llm_config(self,llm_config:LLMConfig)->LLMConfig:
        app_config = await self._load_app_config()

        if not llm_config.api_key:
            llm_config.api_key = app_config.llm_config.api_key

        app_config.llm_config = llm_config
        self.app_repo.save(app_config)
        return app_config.llm_config

    async def get_agent_config(self) -> AgentConfig:
        return (await self._load_app_config()).agent_config

    async def update_agent_config(self,agent_config:AgentConfig)->None:
        app_config = await self._load_app_config()

        app_config.agent_config = agent_config
        self.app_repo.save(app_config)
        return app_config.agent_config

    async def get_mcp_servers(self)->List[ListMCPServerItem]:
        app_config = await self._load_app_config()
        mcp_servers = []
        mcp_client_manager = McpClientManager(mcp_config=app_config.mcp_config)
        try:
            await mcp_client_manager.initialize()
            tools_by_server = mcp_client_manager.tools
            for server_name,server_config in app_config.mcp_config.mcpServers.items():
                if isinstance(tools_by_server, dict):
                    server_tools = tools_by_server.get(server_name, [])
                else:
                    server_tools = tools_by_server
                tool_names = [
                    getattr(tool, "name", None) or str(tool)
                    for tool in (server_tools or [])
                ]
                mcp_servers.append(ListMCPServerItem(
                    server_name = server_name,
                    enabled=server_config.enabled,
                    transport=server_config.transport,
                    tools = tool_names,
                ))
            return mcp_servers

        finally:
            await mcp_client_manager.cleaup()

    async def update_and_create_mcp_servers(self,mcp_config:MCPConfig)->MCPConfig:
        app_config = await self._load_app_config()
        app_config.mcp_config.mcpServers.update(mcp_config.mcpServers)
        self.app_repo.save(app_config)
        return app_config.mcp_config

    async def delete_mcp_server(self,server_name:str)->MCPConfig:
        app_config = await self._load_app_config()
        if server_name not in app_config.mcp_config.mcpServers:
            raise ModuleNotFoundError(f"没有找到该mcp服务:{server_name}")
        del app_config.mcp_config.mcpServers[server_name]
        self.app_repo.save(app_config)
        return app_config.mcp_config

    async def set_mcp_server_enabled(self,server_name:str,enabled:bool)->MCPConfig:
        app_config = await self._load_app_config()
        if server_name not in app_config.mcp_config.mcpServers:
            raise ModuleNotFoundError(f"没有找到该mcp服务:{server_name}")
        app_config.mcp_config.mcpServers[server_name].enabled = enabled
        self.app_repo.save(app_config)
        return app_config.mcp_config

    async def create_a2a_server(self,base_url:str)->A2AConfig:
        app_config = await self._load_app_config()

        a2a_server_config = A2AServerConfig(
            id=str(uuid.uuid4()),
            enabled=True,
            base_url=base_url
        )

        app_config.a2a_config.a2a_servers.append(a2a_server_config)
        self.app_repo.save(app_config)


    async def get_a2a_server(self)-> List[ListA2AServerItem]:
        app_config = await self._load_app_config()
        app_client = A2AClientManager(app_config.a2a_config)
        a2a_servers = []
        try:
            await app_client.initialize()
            agent_cards = app_client.agent_cards

            for id,agent_card in agent_cards.items():
                capabilities = agent_card.get("capabilities") or {}
                a2a_servers.append(
                    ListA2AServerItem(
                        id=id,
                        server_name=agent_card.get("name",""),
                        description=agent_card.get("description",""),
                        input_mode=agent_card.get("defaultInputModes") or [],
                        output_mode=agent_card.get("defaultOutputModes") or [],
                        streaming = capabilities.get("streaming",False),
                        push_notifications = capabilities.get("pushNotifications",False),
                        enabled=agent_card.get("enabled",False)
                    )
                )

        finally:
            await app_client.clearup()

        return a2a_servers

    async def set_a2a_server_enabled(self,a2a_id:str,enabled:bool)->A2AConfig:
        app_config = await self._load_app_config()

        idx = None
        for item_idx,item in enumerate(app_config.a2a_config.a2a_servers):
            if item.id == a2a_id:
                idx = item_idx
                break
        if idx is None:
            raise NotFoundError(f"该a2a服务{a2a_id}不存在，请核实后重试")
        app_config.a2a_config.a2a_servers[idx].enabled = enabled
        self.app_repo.save(app_config)
        return app_config.a2a_config

    async def delete_a2a_server(self,a2a_id:str)->A2AConfig:
        app_config = await self._load_app_config()

        idx = None
        for item_idx,item in enumerate(app_config.a2a_config.a2a_servers):
            if item.id == a2a_id:
                idx = item_idx
                break
        if idx is None:
            raise NotFoundError(f"该a2a服务{a2a_id}不存在，请核实后重试")
        del app_config.a2a_config.a2a_servers[idx]
        self.app_repo.save(app_config)
        return app_config.a2a_config