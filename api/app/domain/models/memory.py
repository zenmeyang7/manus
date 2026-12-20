from pydantic import BaseModel,Field,field_validator
import logging
from typing import List,Dict,Any

logger = logging.getLogger(__name__)

class Memory(BaseModel):
    messages:List[Dict[str,Any]] = Field(default_factory=list)

    @field_validator("messages",mode="before")
    @classmethod
    def _drop_invalid_messages(cls,value:Any)->List[Dict[str,Any]]:
        """兼容历史脏数据，过滤掉不是字典的消息内容"""
        if not isinstance(value,list):
            return []
        return [message for message in value if isinstance(message,dict)]

    @classmethod
    def get_role(cls,message:Dict[str,Any]) -> str:
        return message.get("role")

    def add_message(self,message:Dict[str,Any])->None:
        self.messages.append(message)

    def add_messages(self,messages:List[Dict[str,Dict]]) -> None:
        self.messages.extend(messages)

    def get_messages(self)->List[Dict[str,Any]]:
        return self.messages

    def get_last_message(self)->Dict[str,Any]:
        return self.messages[-1] if len(self.messages)>0 else None

    def roll_back(self)->None:
        self.messages = self.messages[:-1]

    def compact(self)->None:
        """记忆压缩，将记忆中已经执行的工具(搜索/网页源码获取/浏览器访问结果等)这类已经执行过的工具结果删掉"""
        for message in self.messages:
            if self.get_role(message) == "tool":
                if message.get("function_name") in ["browser_view","browser_navigate"]:
                    message["content"] = "(removed)"
                    logger.debug(f"从记忆中移除对应工具的结果:{message["function_name"]}")

    @property
    def empty(self)->bool:
        return len(self.messages) == 0