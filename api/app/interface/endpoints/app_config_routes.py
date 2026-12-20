from typing import Dict, Optional

from fastapi import APIRouter, Body, Depends

from app.application.service.app_config_servies import Appconfigserveis
from app.interface.schemas import Response
from app.domain.models.app_config import LLMConfig,AgentConfig, MCPConfig
from app.interface.schemas.app_config import ListMCPServerResponse,ListA2AServerResponse
from app.interface.service_dependencies import get_app_config_server

api_config_router = APIRouter(prefix="/api_config",tags=["设置模块"])

@api_config_router.get(
    path="/llm",
    response_model=Response[LLMConfig],
    summary="获取llm配置信息",
    description="包含llm供应商的baseurl,api_key,model_name.max_tokens"
)
async def get_llm_config(app_config_servies:Appconfigserveis = Depends(get_app_config_server))->Response[LLMConfig]:
    config = await app_config_servies.get_llm_config()
    return Response.success(data=config.model_dump(exclude={"api"}))

@api_config_router.post(path="/llm",
             response_model=Response[LLMConfig],
             summary="更新llm配置信息",
             description="更新llm中供应商的配置信息，api_key为空的时候表示不更新该字段")
async def update_llm_config(llm_config:LLMConfig,
                            app_config_servies:Appconfigserveis = Depends(get_app_config_server)
                            )->LLMConfig:
    updated_llm_config = await app_config_servies.update_llm_config(llm_config=llm_config)
    return Response.success(
        msg = "更新LLM配置信息配置成功",
        data=updated_llm_config.model_dump(exclude={"api"})
    )

@api_config_router.get(
    path="/agent",
    response_model=Response[AgentConfig],
    summary="获取agent配置信息",
    description="包含agent的配置信息,包括最大循环次数，最大重试次数"
)
async def get_agent_config(app_config_servies:Appconfigserveis = Depends(get_app_config_server))->Response[AgentConfig]:
    config = await app_config_servies.get_agent_config()
    return Response.success(data=config.model_dump())


@api_config_router.post(path="/agent",
             response_model=Response[AgentConfig],
             summary="更新llm配置信息",
             description="更新llm中供应商的配置信息，api_key为空的时候表示不更新该字段")
async def update_agent_config(llm_config:AgentConfig,
                            app_config_servies:Appconfigserveis = Depends(get_app_config_server)
                            )->AgentConfig:
    updated_llm_config = await app_config_servies.update_agent_config(agent_config=llm_config)
    return Response.success(
        msg = "更新LLM配置信息配置成功",
        data=updated_llm_config.model_dump()
    )

@api_config_router.get(
    path = "/mcp_servers",
    response_model = Response[ListMCPServerResponse],
    summary = "获取MCP服务器工具列表",
    description="获取当前系统的MCP服务器列表，包含服务器名字、工具列表、启用状态"
)
async def get_mcp_server(app_config_service:Appconfigserveis=Depends(get_app_config_server))->Response:
    mcp_servers = await app_config_service.get_mcp_servers()
    return Response.success(
        msg = "success",
        data=ListMCPServerResponse(mcp_servers=mcp_servers)
    )

@api_config_router.post(
    path="/mcp_servers",
    response_model = Response,
    summary="新增mcp服务配置，支持传递一个或者多个配置",
    description="传递MCP配置信息为系统新增MCP工具"
)
async def create_mcp_server(mcp_config:MCPConfig,app_config_service:Appconfigserveis=Depends(get_app_config_server))->None:
    await app_config_service.update_and_create_mcp_servers(mcp_config)
    return Response.success(msg="mcp配置服务创建成功")

@api_config_router.post(
    path="/mcp_servers/{server_name}/delete",
    response_model=Response,
    summary="删除mcp服务配置",
    description="根据传递的MCP服务名字删除指定的MCP服务i"
)
async def delete_mcp_server(
    server_name:str,
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[Optional[Dict]]:
    await app_config_service.delete_mcp_server(server_name)
    return Response.success(msg="删除mcp服务配置成功")

@api_config_router.post(
    path = "/mcp_servers/{server_name}/enable",
    response_model=Response,
    summary="启动mcp服务",
    description="根据传递的server_name+enable更新指定mcp服务的启用状态"
)
async def set_mcp_server_enable(
    server_name:str,
    enabled:bool = Body(...),
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[Optional[Dict]]:
    await app_config_service.set_mcp_server_enabled(server_name,enabled)
    return Response.success(msg="mcp服务启动成功")

@api_config_router.get(
    path="/a2a-servers",
    response_model=Response[ListA2AServerResponse],
    summary="获取a2a服务器列表",
    description="获取项目中已配置的a2a服务列表"
)
async def get_a2a_servers(
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[ListA2AServerResponse]:
    result = await app_config_service.get_a2a_server()
    return Response.success(
        msg="服务获取成功",
        data=ListA2AServerResponse(a2a_servers=result)
    )

@api_config_router.post(
    path="/a2a-servers-add",
    response_model = Response[Optional[Dict]],
    summary="新增a2a服务器",
    description="为项目新增a2a服务器"
)
async def create_a2a_server(
    base_url:str = Body(...,embed=True),
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[Optional[Dict]]:
    await app_config_service.create_a2a_server(base_url)
    return Response.success(msg="新增a2a服务配置成功")

@api_config_router.post(
    path="/a2a-servers/{a2a_id}/delete",
    response_model=Response[Optional[Dict]],
    summary="删除a2a服务器",
    description="根据a2a服务让id标识删除指定的a2a服务"
)
async def delete_a2a_server(
    a2a_id:str,
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[Optional[Dict]]:
    await app_config_service.delete_a2a_server(a2a_id)
    return Response.success(msg="删除a2a服务器成功")

@api_config_router.post(
    path="/a2a-servers/{a2a_id}/enabled",
    response_model=Response[Optional[Dict]],
    summary="更新a2a服务的启用状态",
    description=""
)
async def enabled_a2a_server(
    a2a_id:str,
    enabled:bool = Body(...),
    app_config_service:Appconfigserveis=Depends(get_app_config_server)
)->Response[Optional[Dict]]:
    await app_config_service.set_a2a_server_enabled(a2a_id,enabled)
    return Response.success(msg="a2a服务更新成功")
