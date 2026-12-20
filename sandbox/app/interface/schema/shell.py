from typing import Optional

from pydantic import BaseModel, Field

class ExecCommandRequest(BaseModel):
    session_id:Optional[str] = Field(default=None,description="目标shell会话的唯一标识")
    exec_dir:Optional[str] = Field(default=None,description="目标shell的执行目录")
    command:str = Field(default=...,description="执行的命令")

class ViewShellRequest(BaseModel):
    session_id:str = Field(default=None,description="目标shell会话的唯一标识")
    console:Optional[bool] = Field(default=None,description="是否返回控制台记录列表")

class WaitForProcessRequest(BaseModel):
    session_id:str = Field(default=None,description="目标shell会话的唯一标识")
    seconds:Optional[int] = Field(default=None,description="目标会话进程等待的时间")

class WriteToProcessRequest(BaseModel):
    session_id:str =  Field(default=None,description="目标shell会话的唯一标识")
    input_text:str = Field(description="写入的内容文本")
    press_key :str = Field(default=True,description="是否按下enter键，默认为true")

class KillProcessRequest(BaseModel):
    session_id:str =  Field(default=None,description="目标shell会话的唯一标识")