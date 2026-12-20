from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel,HttpUrl,Field,ConfigDict,model_validator

class LLMConfig(BaseModel):
    base_url:HttpUrl = "https://api.deepseek.com/v1"
    api_key:str = ""
    model_name:str = "deepseek-reasoner"
    temperature:float = Field(default=0.7)
    max_tokens:int = Field(default=8192,ge=0)

class AgentConfig(BaseModel):
    max_iteration:int = Field(default=100,gt=0,lt=1000)
    max_retries:int =Field(default=4,gt=3,lt=10)
    max_search_results:int = Field(default=10,gt=1,lt=30)

class MCPTransport(str,Enum):
    STDIO = "stdio"
    SSE = "sse"
    STREAMABLE_HTTP = "streamable_http"

class MCPServerConfig(BaseModel):
    transport:MCPTransport = MCPTransport.STREAMABLE_HTTP
    enabled:bool = True
    description:Optional[str] = None
    env:Optional[Dict[str,Any]] = None

    # stdio
    command:Optional[str] = None
    args:Optional[List[str]] = None

    # streamable_http
    url:Optional[str] =None
    headers:Optional[Dict[str,Any]] = None

    model_config = ConfigDict(extra="allow")
    
    @model_validator(mode="after")
    def validate_mcp_server_config(self):
        if self.transport in [MCPTransport.STREAMABLE_HTTP,MCPTransport.SSE]:
            if not self.url:
                raise ValueError("在sse或者streamable_https传输协议中必须传输url")

        if self.transport == MCPTransport.STDIO:
            if not self.command:
                raise ValueError("在stdio模式下必须有command")

        return self

class MCPConfig(BaseModel):
    mcpServers:Dict[str,MCPServerConfig] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow",arbitrary_types_allowed=True)

class A2AServerConfig(BaseModel):
    id:str = Field(default_factory=lambda:str(uuid.uuid4()))
    base_url:str
    enabled:bool = True

class A2AConfig(BaseModel):
    a2a_servers:List[A2AServerConfig] = Field(default_factory=list)

class AppConfig(BaseModel):
    llm_config:LLMConfig
    agent_config:AgentConfig
    mcp_config:MCPConfig
    a2a_config:A2AConfig
    model_config = ConfigDict(extra="allow")