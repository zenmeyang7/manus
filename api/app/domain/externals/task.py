from abc import ABC,abstractmethod
from typing import Protocol,Optional
from app.domain.externals.message_queue import MessageQueue

#将任务以及任务的运行进行解耦

class TaskRunner(ABC):
    @abstractmethod
    async def invoke(self,task:"Task") -> None:
        """调用任务并执行"""
        raise NotImplementedError
    
    @abstractmethod
    async def destory(self) ->None:
        """销毁任务并释放资源，包括网络连接，释放内存，清理临时内存，清理后台进程"""
        raise NotImplementedError

    @abstractmethod
    async def on_done(self,task:"Task") -> None:
        """执行任务是的回调函数"""
        raise NotImplementedError

class Task(Protocol):
    """定义任务相关的操作接口协议"""

    async def invoke(self) -> None:
        """运行当前任务"""
        ...

    def cancel(self) -> None:
        """取消当前任务"""
        ...

    @property
    def input_stream(self) -> MessageQueue:
        """输入流"""
        ...

    @property
    def out_stream(self) -> MessageQueue:
        """输出流"""
        ...
    
    @property
    def id(self) -> None:
        """任务id"""
        ...

    @property
    def done(self)->bool:
        """任务是否完成"""
        ...

    @classmethod
    def get(cls,task_id:str) -> Optional["Task"]:
        """根据task_id找到任务"""
        ...

    @classmethod
    def create(cls,task_runner:TaskRunner) -> "Task":
        """用task_runner去创建任务"""
        ...

    @classmethod
    def destroy(cls)->None:
        """销毁任务"""
        ...