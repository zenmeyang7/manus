from app.domain.externals.json_parser import JSONParser
from typing import Dict,List,Any,Optional,Union
import json_repair
class RepairJSONParser(JSONParser):
    async def invoke(self,text=str,default_value:Optional[Any]=None)->Union[List,Dict,Any]:
        if not text or not text.strip():
            if default_value is not None:
                return default_value
            raise ValueError("json文本为空")
        return json_repair.repair_json(text,ensure_ascii=False,return_objects=True)
