from pydantic import BaseModel
import uuid
from typing import Literal,Optional

class Benchmark(BaseModel):
    task_id:uuid
    category:str
    input:str
    attachments:Optional[list[str]]
    expected_behavior:list[str]
    expected_output:dict
    assertions:list[str]
    difficulty:Literal["easy","medium","difficult"]

