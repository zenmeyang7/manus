import uuid
from pydantic import BaseModel, Field,field_validator
from typing import List,Any,Optional
from enum import Enum

class ExecutionStatus(str,Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

def _normalize_legacy_status(value:Any)->Any:
    """兼容历史脏数据，将旧版本写入的'strat'状态统一修正为running"""
    if isinstance(value,str) and value.lower() in ("strat","started"):
        return ExecutionStatus.RUNNING
    return value

class Step(BaseModel):
    id:str = Field(default_factory=lambda:str(uuid.uuid4()))
    description:str = ""
    status:ExecutionStatus = ExecutionStatus.PENDING
    result:Optional[str] = None
    error:Optional[str] = None
    success:bool = False #是否执行成功
    attachments:List[str] = Field(default_factory=list) #附件信息

    @field_validator("status",mode="before")
    @classmethod
    def _fix_status(cls,value:Any)->Any:
        return _normalize_legacy_status(value)

    @property
    def done(self)->bool:
        return self.status in [ExecutionStatus.COMPLETED,ExecutionStatus.FAILED]


class Plan(BaseModel):
    """规划模型，用于存储用户传递消息拆分出来的子任务和子步骤"""
    id:str = Field(default_factory=lambda :str(uuid.uuid4()))
    title:str = "" # 任务标题
    goal:str = "" #任务目标
    language:str = ""# 任务语言
    steps:List[Step] = Field(default_factory=list)
    message:str = "" #用户传递的消息
    status:ExecutionStatus = ExecutionStatus.PENDING
    error:Optional[str] = None

    @field_validator("status",mode="before")
    @classmethod
    def _fix_status(cls,value:Any)->Any:
        return _normalize_legacy_status(value)

    @property
    def done(self)->bool:
            return self.status in [ExecutionStatus.COMPLETED,ExecutionStatus.FAILED]

    def get_next_step(self)->Optional[Step]:
        for step in self.steps:
            if not step.done:
                return step
        return None

    
        