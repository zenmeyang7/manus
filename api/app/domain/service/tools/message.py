
from typing import List, Optional, Union

from app.domain.models.tool_result import ToolResult

from .base import BaseTool,tool

class MessageTool(BaseTool):
    name:str = "message"
    def __init__(self)->None:
        super().__init__()

    @tool(
        name="message_notify_user",
        description="向用户发送消息,且无需用户灰度，用于确认收到消息，提供进度更新，报告任务完成情况",
        parameters={
            "text":{
                "type":"string",
                "description":"要显示给用户的消息文本"
            }
        },
        required=["text"]
    )
    async def message_notify_user(self,text:str)->ToolResult:
        return ToolResult(success=True,data="Continue")

    @tool(
        name="message_ask_user",
        description="向用户提问，并等待回复，用于请求澄清，寻求确认，或者手机额外信息，权限升级等",
        parameters={
            "text":
            {
                "type":"string",
                "description":"要展示给用户的问题文本"
            },
            "attachments":{
                "anyOf":[
                    {"type":"string"},
                    {"items":{"type":"string"},"type":"array"}
                ],
                "description":"(可选)与问题相关的附件"
            },
            "suggest_user_takeover":{
                "type":"string",
                "enum":["none","browser"],
                "description":"(可选)建议用户接管的操作"
            },
        },
        required=["text"]
    )
    async def message_ask_user(
        self,
        text:str,
        attachments:Optional[Union[str,List[str]]]=None,
        suggest_user_takeover:Optional[str] = None
    )->ToolResult:
        return ToolResult(success=True)