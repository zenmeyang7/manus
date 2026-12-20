import asyncio
from typing import Dict, Optional
import uuid

from app.domain.externals.task import Task,TaskRunner
from app.infrastructure.external.message_queue.redis_message_queue import RedisStreamMessageQueue
import logging
logger = logging.getLogger(__name__)
class RedisStreamTask(Task):
    # 定义一个全局变量用来存储所有任务
    _task_registry:Dict[str,"RedisStreamTask"] = {}
    def __init__(self,task_runnner:TaskRunner)->None:
        self._task_runner = task_runnner
        self._id =str(uuid.uuid4())
        self._execution_task:Optional[asyncio.Task] = None

        self._input_stream_name = f"task:input:{self._id}"
        self._output_stream_name = f"task:output:{self._id}"

        self._input_stream =  RedisStreamMessageQueue(self._input_stream_name)
        self._output_stream = RedisStreamMessageQueue(self._output_stream_name)

        RedisStreamTask._task_registry[self._id] = self

    async def _cleanup_registry(self)->None:
        RedisStreamTask._task_registry.pop(self._id, None)

    async def _on_task_done(self)->None:
        """检查taskrunner是否存在，如果存在，当任务调用完成后就职系那个回调函数"""
        if self._task_runner:
            asyncio.create_task(self._task_runner.on_done(self))

        # 清除当前任务对应的资源
        await self._cleanup_registry()

    async def _execute_task(self):
        try:
            await self._task_runner.invoke(self)
        except asyncio.CancelledError:
            logger.info(f"任务{self._id}执行被取消")
            raise
        except Exception as e:
            logger.error(f"任务{self._id}执行出现异常")
        finally:
            await self._on_task_done()

    async def invoke(self) -> None:
        if self.done:
            self._execution_task = asyncio.create_task(self._execute_task())
            logger.info(f"任务{self._id}开始执行")

    def cancel(self)->bool:
        if not self.done:
            self._execution_task.cancel()

            #清除当前任务
            return True
        return True

    @property
    def input_stream(self):
        return self._input_stream

    @property
    def out_stream(self):
        return self._output_stream

    @property
    def id(self):
        return self._id

    @property
    def done(self)->bool:
        if self._execution_task is None:
            return True
        if self._execution_task.done():
            return True
        else:
            return False

    @classmethod
    def get(cls,task_id:str)->Optional["Task"]:
        return RedisStreamTask._task_registry.get(task_id)

    @classmethod
    def create(cls,task_runner:TaskRunner) -> "Task":
        return cls(task_runner)

    @classmethod
    async def destory(cls) ->None:
        for task_id in RedisStreamTask._task_registry:
            task = RedisStreamTask._task_registry[task_id]
            task.cancel()

            if task._task_runner:
                await task._task_runner.destory()
        cls._task_registry.clear()