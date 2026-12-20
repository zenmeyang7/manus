from typing import List, Optional

from pydantic import BaseModel, Field

from app.domain.models.app_config import MCPTransport

class ListMCPServerItem(BaseModel):
    server_name:str
    enabled:bool = True
    transport:MCPTransport = MCPTransport.STREAMABLE_HTTP
    tools:List[str] = Field(default_factory = list)

class ListMCPServerResponse(BaseModel):
    mcp_servers:List[ListMCPServerItem] = Field(default_factory=list)

class ListA2AServerItem(BaseModel):
    id:str
    server_name:str
    description:str
    input_mode:List[str] = Field(default_factory=list,description="a2a的输入规定")
    output_mode:List[str] = Field(default_factory=list,description="a2a的输出格式")
    streaming:bool = False #是否支持流式
    push_notifications:bool = False #是否支持推送通知
    enabled:bool = True #启用状态

class ListA2AServerResponse(BaseModel):
    a2a_servers:List[ListA2AServerItem]