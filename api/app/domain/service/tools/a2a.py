from contextlib import AsyncExitStack
import logging
from typing import Any, Dict, List, Optional
import uuid
import httpx
from openai import BaseModel
from app.domain.models.app_config import A2AConfig
from app.application.errors.exceptions import SeverRequestError, is_retryable_error
from app.domain.models.tool_result import ToolResult
from app.domain.service.tools.base import BaseTool, tool
logger = logging.getLogger(__name__)

"""
a2a开发思路
1、在agent执行中，可能需要多次调用Remote-agent,但是
a2a中agent-card.json请求时网络io，相对耗时,所以需要缓存agent-card的相关信息,
只有在初始化a2a客户端的时候才初始化一次,
更新a2a服务器的时候更新
2、在前端ui中，无论a2a服务是否启动，都会展示card信息,但是呢,
在执行/规划agenr中，我们只传递启动的a2a服务，所以a2a客户端管理器必须动态接收配置
3、一个a2a客户端回同时管理多个agent，但是不同a2a服务有可能name是一个的
所以必须要配置一个唯一的标识id
4、由于使用htppx客户端，这个客户端需要创建上下文/释放资源，所以可以使用asyncexitstack
来管理异步上下文，避免大量使用with..as的嵌套组合
5、a2aclientmanager的初始化非常耗时一次请求中只初始化一次
6、a2a配置是写在config.yml中的并直接暴露给开发者，有可能开发者回手动修改
所以在使用的时候，最多需要做多一次检验
7、a2a客户端管理器只实现两个方法 get_remote_agent_cards,call_remote_agent
8、a2a客户端管理器停止时必须清楚对应资源，涵盖了缓存，异步上下文管理器避免资源泄露
"""

class A2AClientManager:
    def __init__(self,a2a_config:Optional[A2AConfig])->None:
        self._a2a_config =a2a_config
        self._exit_stack:AsyncExitStack = AsyncExitStack()
        self._httpx_client:Optional[httpx.AsyncClient] = None
        self._agent_cards:Dict[str,Any] = {}
        self._initialized:bool = False

    @property
    def agent_cards(self)->Dict[str,Any]:
        return self._agent_cards

    async def _get_a2a_agent_cards(self)->List[Dict[str,Any]]:
        for server in self._a2a_config.a2a_servers:
            try:
                agent_card_response = await self._httpx_client.get(
                    url=f"{server.base_url}/.well-known/agent-card.json"
                )
                agent_card_response.raise_for_status()
                agent_card = agent_card_response.json()
                agent_card["enabled"] = server.enabled
                self._agent_cards[server.id] = agent_card
            except Exception as e:
                logger.warning(f"加载a2a服务{server.id}失败")
        return self._agent_cards

    async def initialize(self)->None:
        if self._initialized:
            return
        try:
            self._httpx_client = await self._exit_stack.enter_async_context(
                httpx.AsyncClient(timeout=600)
            )
            logger.info(f"加载{len(self._a2a_config.a2a_servers)}个服务")
            await self._get_a2a_agent_cards()
            self._initialized = True
        except Exception as e:
            logger.error(f"a2a客户端初始化失败")
            raise SeverRequestError(f"a2a客户端初始化失败")

    async def invoke(self,agent_id:str,query:str)->ToolResult:
        if agent_id not in self._agent_cards:
            return ToolResult(success=False,message="该远程agent不存在")
        agent_card = self._agent_cards[agent_id]

        url = agent_card.get("url","")
        if url == "":
            return ToolResult(success=False,message="该远程agent调用端点不存在")
        try:
            agent_response = await self._httpx_client.post(
                url,
                json={
                    "id":str(uuid.uuid4()),
                    "jsonrpc":"2.0",
                    "method":"message/send",
                    "params":{
                        "message":{
                            "messageId":uuid.uuid4().hex,
                            "role":"user",
                            "parts":[
                                {"kind":"text","text":query}
                            ]
                        }
                    }
                },
            )
            agent_response.raise_for_status()
            result = agent_response.json()
            return ToolResult(success=True,message="调用远程message成功",data=result)
        except Exception as e:
            logger.error(f"调用远程agent[{agent_id}:{url}]出错:{str(e)}")
            if is_retryable_error(e):
                # 连接失败/超时/限流/5xx 交给智能体重试
                raise
            return ToolResult(
                success=False,
                message=f"调用远程agent[{agent_id}:{url}]出错:{str(e)}"
            )

    async def clearup(self)->None:
        try:
            await self._exit_stack.aclose()
            self._agent_cards = None
            self._initialized = False
            logger.info("清楚a2a客户端成功")
        except Exception as e:
            logger.error(f"清理a2a客户端失败")


class A2ATool(BaseTool):
    name:str = "a2a"
    def __init__(self)->None:
        super().__init__()
        self._initialized:bool = False
        self.manager :Optional[A2AClientManager] = None

    async def intialize(self,a2a_config:Optional[A2AConfig]=None)->None:
        if not self._initialized:
            self.manager = A2AClientManager(a2a_config)
            await self.manager.initialize()
            self._initialized=True

    @tool(
        name="get_remote_agent_cards",
        description="获取a2a里面的agent卡片信息",
        parameters={},
        required=[]
    )
    async def get_remote_agent_cards(self) -> ToolResult:
        agent_cards = []
        for id,agent_card in self.manager.agent_cards.items():
            agent_cards.append(
                {
                    "id":id,
                    **agent_card
                }
            )
        return ToolResult(
            success=True,
            message="获取Agent卡片信息列表成功",
            data = agent_cards
        )

    @tool(
        name="call_remote_agent",
        description="根据传递的id+query(分配给远程agent完成的任务query)调用远程agent完成对远程agent的调用",
        parameters={
            "id":{
                "type":"string",
                "description":"需要调用远程的id，格式参考get_remote_agent_cards"
            },
            "query":
            {
                "type":"string",
                "description":"需要分配给该远程agent实现的任务/需求query"
            }
        },
        required=["id","query"]
    )
    async def call_remote_agent(self,id:str,query:str)->ToolResult:
        return await self.manager.invoke(id,query)