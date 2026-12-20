# 消息队列

from typing import Protocol,Any,Tuple

class MessageQueue(Protocol):
    """任务的消息队列"""
    async def put(self,message:Any) -> str:
        """放入一条消息"""
        ...

    async def get(self,start_id:str=None,block_ms:int=None) ->Tuple[str,Any]:
        """根据start_id和block_ms来读取消息信息"""
        ...

    async def pop(self)->Tuple[str,Any]:
        """获取第一条消息"""
        ...

    async def clear(self)->None:
        """清楚所有消息"""
        ...

    async def is_empty(self)->bool:
        """判断消息队列是否为空"""
        ...

    async def size(self) -> int:
        """返回消息队列的大小"""
        ...

    async def delete(self,message_id:str)->bool:
        """根据message_id删除对应的消息"""
        ...