from typing import BinaryIO, Optional, Protocol, Self

from app.domain.externals.browser import Browser

from app.domain.models.tool_result import ToolResult

class Sandbox(Protocol):
    async def exec_command(self,session_id:str,exec_dir:str,command:str)->ToolResult:
        ...

    async def read_shell_output(self,session_id:str,console:bool=False) -> ToolResult:
        """根据传递的会话id+是否返回控制台记录获取shell结果"""

    async def wait_process(self,session_id:str,seconds:Optional[int]=None)->ToolResult:
        """根据传递的会话id+秒数等待程序执行"""
        ...

    async def write_shell_input(self,
                session_id:str,
                input_text:str,
                press_enter:bool = True,
                ) -> ToolResult:
        """根据传递会话id+文本内容+是否回车键写入内容到进程中"""
        ...

    async def kill_process(self,session_id:str) -> ToolResult:
        ...

    async def write_file(
            self,
            filepath:str,
            content:str,
            append:bool = False,
            leading_newline:bool = False,
            trailing_newline:bool = False,
            sudo:bool = False
    )->ToolResult:
        """根据传递的文件路径+写入内容+追加模式+前后内容新行+超级权限写入对应的文件"""
        ...

    async def read_file(
            self,
            filepath:str,
            start_line:Optional[int]=None,
            end_line:Optional[int] = None,
            sudo:bool = False,
            max_length:int = 10000,
    )->ToolResult:
        """写入文件"""
        ...

    async def check_file_exists(self,filepath:str)->ToolResult:
        """"判断文件是否存在"""
        ...

    async def delete_file(self,filepath:str)->ToolResult:
        """列出该路径下的所有文件"""
        ...

    async def list_files(self,dir_path:str) -> ToolResult:
        """列出目录下的所有文件"""
        ...

    async def replace_in_file(
            self,
            file_path:str,
            olf_str:str,
            new_str:str,
            sudo:bool = False
    )->ToolResult:
        """根据传递文件路径+新旧内容完成文件内容替换"""
        ...

    async def search_file(self,filepath:str,regx:str,sudo:bool=False)->ToolResult:
        ...

    async def find_files(self,dir_path,glob_pattern:str)->ToolResult:
        ...

    async def upload_file(self,file_data:BinaryIO,filepath:str,filename:str)->ToolResult:
        """根据文件源数据+路径+文件名将文件上传到沙箱"""

    async def download_file(self,filepath:str)->BinaryIO:
        ...

    async def ensure_sandbox(self)->None:
        ...

    async def destory(self)->bool:
        """销毁沙箱"""
        ...

    async def get_browser(self)->Browser:
        """获取沙箱中的浏览器实例"""
        ...

    @property
    def id(self)->str:
        ...

    @property
    def cdp_url(self)->str:
        ...

    @property
    def ync_url(self) -> str:
        """只读属性,远程桌面连接"""

    @classmethod
    async def create(cls)-> Sandbox:
        """快速创建沙箱"""
        ...

    @classmethod
    async def get(cls) -> Sandbox:
        """快速获取沙箱"""
        ...
