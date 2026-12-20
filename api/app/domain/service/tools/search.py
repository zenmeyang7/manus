from typing import Optional

from app.domain.models.tool_result import ToolResult

from .base import BaseTool,tool
from app.domain.externals.search import SearchEngine
from app.domain.models.search import SearchResult

class SearchTool(BaseTool):
    """搜索工具包"""
    def __init__(self,search_engine:SearchEngine)->None:
        super().__init__()
        self._search_engine = search_engine

    @tool(name="search_web",description="全网搜索引擎，当需要获取实时信息(如突发新闻、天气)、补充内部知识库未涵盖的内容或进行事实核查时使用，该工具会返回相关的摘要和链接",
          parameters={
              "query":{
                  "type":"string",
                  "description":"针对搜索引擎优化的查询词，请提取问题中的黑奴实体和关键词(3-5个)，避免使用完整的自然语言工具(例如将'今天北京的天气怎么样'改为'北京 天气')"
              },
              "date_range":{
                  "type":"string",
                  "enum":["all","past_hour","past_day","past_week","past_month","past_year"],
                  "description":"搜索结果的事件范围过滤(可选),当用户询问特定时效性的新闻时，必须使用该字段",
              }
          },
          required=["query"]
          )
    async def search_web(self,query:str,date_range:Optional[str]=None)->ToolResult[SearchResult]:
        return await self._search_engine.invoke(query=query,date_range=date_range)
