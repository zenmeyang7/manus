from typing import Any, Dict, List, Optional, Protocol, Union
class JSONParser(Protocol):
    async def invoke(self,text:str,default_value:Optional[Any] = None) -> Union[Dict,List,Any]:
        """调用函数，对传递进行的文本进行解析"""
        ...