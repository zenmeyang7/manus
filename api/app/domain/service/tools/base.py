import inspect
from typing import Dict,Any,List,Callable,Optional

from app.domain.models.tool_result import ToolResult

def tool(
        name:str,
        description:str,
        parameters:Optional[Dict[str,Dict[str,Any]]] = None,
        required:Optional[List[str]] = None,
         )->callable:
    parameters = parameters or {}
    required = required or []

    def decorator(func):
        tool_schema = {
            "type":"function",
            "function":{
                "name":name,
                "description":description,
                "parameters":{
                    "type":"object",
                    "properties":parameters,
                    "required":required,
                },
            }
        }
        func._tool_name = name
        func._tool_description = description
        func._tool_parameters = parameters
        func._tool_schema = tool_schema
        return func

    return decorator

class BaseTool:
    """基础工具类，用于定义一个工具类，管理统一工具"""
    name :str = "" # 工具集的名字

    def __init__(self) -> None:
        self._tools_cache = None

    @classmethod
    def _filter_paramters(cls,method:Callable,kwargs:Dict[str,Any])->Dict[str,Any]:
        filter_kwargs = {}
        sign = inspect.signature(method)
        for key,value in kwargs.items():
            if key in sign.parameters:
                filter_kwargs[key] = value
        return filter_kwargs

    def get_tools(self) -> List[Dict[str,Any]]:
        if self._tools_cache is not None:
            return self._tools_cache
        tools=[]
        for _,method in inspect.getmembers(self,inspect.ismethod):
            if hasattr(method,"_tool_name"):
                tools.append(getattr(method,"_tool_schema"))

        self._tools_cache = tools
        return tools

    def has_tool(self,tool_name:str)->bool:
        for _,method in  inspect.getmembers(self,inspect.ismethod):
            if hasattr(method,"_tool_name") and getattr(method,"_tool_name") == tool_name:
                return True
        return False

    async def invoke(self,tool_name,**kwargs)->ToolResult:
        for _,method in inspect.getmembers(self,inspect.ismethod):
            if hasattr(method,"_tool_name") and getattr(method,"_tool_name")==tool_name:
                filtered_kwargs = self._filter_paramters(method,kwargs)
                return await method(**filtered_kwargs)

        return ToolResult(success=False,message=f"工具{tool_name}未找到")

