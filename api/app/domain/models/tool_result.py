from pydantic import BaseModel
from typing import Optional,TypeVar
T = TypeVar("T")

class ToolResult(BaseModel):
    success:bool = True # 是否成功调用
    message:Optional[str] = "" # 额外的信息提示
    data:Optional[T] = None

    @classmethod
    def from_sandbox(cls,code:int,msg:str,data:Optional[T],**kwargs)->"ToolResult":
        return cls(
            success = True if code<300 else False,
            message=msg,
            data=data
        )
     