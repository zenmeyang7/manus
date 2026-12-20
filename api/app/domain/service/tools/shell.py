from typing import Optional

from app.domain.externals.sandbox import Sandbox
from app.domain.models.tool_result import ToolResult

from .base import BaseTool,tool

class ShellTool(BaseTool):
    def __init__(self,sandbox:Sandbox)->None:
        super().__init__()
        self.sandbox=sandbox

    @tool(
        name = "shell_execute",
        description="""根据会话id+执行的目录+命令行来执行命令,可用于运行代码，安装依赖包""",
        parameters={
            "session_id":{
                "type":"string",
                "description":"目标shell会话的唯一标识"
            },
            "exec_dir":{
                "type":"string",
                "description":"命令的执行目录",
            },
            "command":{
                "type":"string",
                "description":"执行的shell命令"
            }
        },
        required=["session_id","exec_dir","command"],
    )
    async def shell_execute(self,session_id:str,exec_dir:str,command:str)->ToolResult:
        return await self.sandbox.exec_command(session_id,exec_dir,command)

    @tool(
        name = "shell_read_output",
        description="查看指定shell会话内容，用于检查命令执行结果或监控输出",
        parameters={
            "session_id":{
                "type":"string",
                "description":"目标shell会话的唯一标识"
            },
        },
        required=["session_id"],
    )
    async def shell_read_output(self,session_id:str)->ToolResult:
        return await self.sandbox.read_shell_output(session_id)

    @tool(
        name="write_shell_input",
        description="根据指定的shell会话，将文本对应的内写入对应的会话中",
        parameters={
            "session_id":{
                            "type":"string",
                            "description":"目标shell会话的唯一标识"
                        },
            "input":{
                "type":"string",
                "description":"写入目标shell会话的内容"
            },
            "press_enter":
            {
                "type":"boolean",
                "description":"输入是否按下回车键"
            }
        },
        required=["session_id","input"]
    )
    async def write_shell_input(self,session_id:str,input:str,press_key:bool)->ToolResult:
        return await self.sandbox.write_shell_input(session_id,input,press_key)

    @tool(
        name="wait_process",
        description="等待指定Shell会话中正在运行的进程返回，在运行耗时较长的命令后使用",
        parameters={
            "session_id":{
                                        "type":"string",
                                        "description":"目标shell会话的唯一标识"
                                    },
            "seconds":{
                "type":"integer",
                "description":"(可选)等待程序执行的秒数"
            }
        },
        required=["session_id"]
    )
    async def wait_process(self,session_id:str,seconds:Optional[int])->ToolResult:
        return await self.sandbox.wait_process(session_id,seconds)

    @tool(
        name="kill_shell",
        description="终止指定的Shell对话,用于停止长时间运行的进程或者处理不需要运行的进程",
        parameters={
            "session_id":{
                    "type":"string",
                    "description":"目标shell会话的唯一标识"
                        },
        },
        required=["session_id"]
    )
    async def kill_shell(self,session_id:str)->ToolResult:
        return await self.sandbox.kill_process(session_id)

    

    

    