from typing import List
import asyncio.subprocess
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

class ConsoleRecord(BaseModel):
    ps1:str
    command:str
    output:str

class Shell(BaseModel):
    process:asyncio.subprocess.Process = Field(...,description="会话中的子进程")
    exec_dir :str = Field(...,description="会话执行目录")
    output:str = Field(...,description="会话输出")
    console_records:List[ConsoleRecord] = Field(default_factory=list,description="Shell会话中的控制记录列表")

    model_config = ConfigDict(
        arbitrary_types_allowed=True,#允许Python原生对象或者自定义的对象作为字段
    )

class ShellWaitResult(BaseModel):
    returncode:int = Field(...,description="子进程是否结束，有就代表结束")

class ShellViewResult(BaseModel):
    session_id:str
    output:str
    console_records:List[ConsoleRecord]

class ShellExecResult(BaseModel):
    session_id :str 
    command:str
    status:str = Field(...,description="命令执行状态")

    returncode:Optional[int] = Field(default=None,description="进程返回代码，只有进程结束时才有值")
    output:Optional[str] = Field(default=None,description="进程执行结果，只有进程结束时才有值")

class ShellWriteResult(BaseModel):
    """Shell命令写入结果模型"""
    status:str = Field(...,description="写入状态")

class ShellKillResult(BaseModel):
    status:str = Field(...,description="进程的状态")
    returncode:int = Field(...,description="进程返回状态")
