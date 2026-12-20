
from typing import Optional

from app.domain.models.tool_result import ToolResult
from app.domain.service.tools.base import BaseTool,tool
from app.domain.externals.sandbox import Sandbox

class FileTool(BaseTool):
    def __init__(self,sandbox:Sandbox):
        super().__init__()
        self.sandbox = sandbox

    @tool(
        name="read_file",
        description="读取文件内容，用于检查文件内容，分析日志或读取配置",
        parameters={
            "filepath":{
                "type":"string",
                "description":"要读取的文件的路径",
            },
            "start_line":{
                "type":"integer",
                "description":"(可选)读取的其实行，索引从0开始",
                },
            "end_line":
            {
                "type":"integer",
                "description":"(可选)结束行号，不包含该行"
            },
            "sudo":{
                "type":"boolean",
                "description":"(可选)是否使用sudo权限"
            },
            "max_length":{
                "type":"integer",
                "description":"(可选)，读取文件的最大行数，最大为10000"
            }
        },
        required=["filepath"]
    )
    async def read_file(self,filepath:str,start_line:Optional[int],end_line:Optional[int],sudo:Optional[bool],max_length:Optional[int])->ToolResult:
        return await self.sandbox.read_file(
            filepath=filepath,
            start_line = start_line,
            end_line = end_line,
            sudo = sudo,
            max_length = max_length
        )

    @tool(
        name="write_file",
        description="对文件进行覆盖，用于创建文件，追加内容或者修改现有文件",
        parameters={
            "filepath":
            {
                "type":"string",
                "description":"要操作文件的绝对路径"
            },
            "content":
            {
                "type":"string",
                "description":"要写入文件的内容"
            },
            "append":{
                "type":"boolean",
                "description":"(可选)是否使用追加模式"
            },
            "leading_newline":
            {
                "type":"boolean",
                "description":"(可选)是否追加前置换行符"
            },
            "trailing_newline":{
                "type":"boolean",
                "description":"(可选)是否添加后置换行符，在内容结尾"
            },
            "sudo":{
                "type":"boolean",
                "description":"(可选)是否使用sudo权限"
            }
        }
    )
    async def write_file(self,filepath:str,
                         content:str,
                         append:Optional[bool],
                         leading_newline:Optional[bool],
                         trailing_newline:Optional[bool],
                         sudo:Optional[bool])->ToolResult:
        return await self.sandbox.write_file(filepath,
                                             content,
                                             append,
                                             leading_newline,
                                             trailing_newline,
                                             sudo)

    @tool(
        name="replace_file",
        description="在文件中替换指定的字符串，用于更新文件中的特定内容或修复代码的错误",
        parameters={
            "filepath":{
                "type":"string",
                "description":"要执行替换操作的文件的绝对路径"
            },
            "old_str":{
                "type":"string",
                "description":"要被替换的原始字符串",
            },
            "new_str":{
                "type":"string",
                "description":"用于替换的新字符串"
            },
            "sudo":{
                "type":"boolean",
                "description":"(可选)是否使用sudo权限"
            }
        },
        required=["filepath","old_str","new_str"]
    )
    async def replace_file(self,filepath:str,old_str:str,new_str:str,sudo:Optional[bool])->ToolResult:
        return await self.sandbox.replace_in_file(filepath,old_str,new_str,sudo)

    @tool(
        name="search_file",
        description="在文件内容中搜索匹配的文本,用于查找文件中的特定内容或模式",
        parameters={
            "filepath":{
                "type":"string",
                "description":"要进行搜索的文件的绝对路径",
            },
            "regx":{
                "type":"string",
                "description":"用于匹配的正则表达式模式"
            },
            "sudo":{
                "type":"boolean",
                "description":"(可选)是否使用sudo权限"
            }
        },
        required=["filepath","regx"]
    )
    async def search_fill(self,filepath:str,regx:str,sudo:Optional[bool])->ToolResult:
        return await self.sandbox.search_file(filepath,regx,sudo)

    @tool(
        name="find_files",
        description="在指定目录中根据名称模式查找文件,用于定位具有特定命名模式的文件",
        parameters={
            "dir_path":{
                "type":"string",
                "description":"要搜索的目录的绝对路径"
            },
            "glob_pattern":{
                "type":"string",
                "description":"使用glob语法通配符的文件名模式"
            }
        },
        required=["dir_path","glob"]
    )
    async def find_files(self,dir_path:str,glob_pattern:str)->ToolResult:
        return await self.sandbox.find_files(dir_path,glob_pattern)

    @tool(
        name="list_files",
        description="列出指定目录下的文件列表信息",
        parameters={
            "dir_path":{
                "type":"string",
                "description":"要列出文件列表的目录的绝对路径"
            }
        },
        required=["dir_path"],
    )
    async def list_files(self,dir_path:str)->ToolResult:
        return await self.sandbox.list_files(dir_path)