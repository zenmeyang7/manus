from pydantic import BaseModel,Field

from typing import TypeVar,Generic,Optional

T = TypeVar("T")

class Response(BaseModel,Generic[T]):
    code:int = 200 # 响应状态码与http状态码一致
    msg:str = "success" # 响应的消息格式
    data:Optional[T] = Field(default_factory=dict) # 默认为空字典

    @staticmethod
    def success(msg:str = "success" , data: Optional[T]=None)->"Response[T]":
        return Response(code=200,msg=msg,data=data if data else None)

    @staticmethod
    def fail(code:int,msg:str,data:Optional[T]=None) ->"Response[T]":
        return Response(code=code,msg=msg,data= data if data else None)
