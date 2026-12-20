from pydantic import BaseModel,Field
import uuid
class File(BaseModel):
    id:str = Field(default_factory=lambda:str(uuid.uuid4()))
    filename:str = "" #文件名字
    filepath:str ="" # 文件本地路径
    key :str = "" # 腾讯云
    extension:str = "" # 文件扩展名
    mime_type:str=""
    size:int = 0 #文件大小