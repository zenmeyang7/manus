from typing import Optional, Protocol

from app.domain.models.tool_result import ToolResult

class SearchEngine(Protocol):
    """搜索引擎API接口"""
    async def invoke(self,query:str,date_range:Optional[str]=None)->ToolResult:
        ...