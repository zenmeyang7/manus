from typing import Optional,List

from pydantic import BaseModel, Field

class SearchResultItem(BaseModel):
    url:str
    title:str
    snippet:str

class SearchResult(BaseModel):
    query:str
    date_range:Optional[str] = None
    total_results:int =0 #搜索结果条数
    results:List[SearchResultItem] = Field(default_fatory=list)
