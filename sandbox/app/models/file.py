from typing import Optional,List

from pydantic import BaseModel, Field

class FileReadResult(BaseModel):
    filepath:str = Field(...,description="要读取的文件路径")
    content:str = Field(...,description="要读取的文件内容")

class FileWriteResult(BaseModel):
    filepath:str = Field(...,description="要写入的文件路径")
    bytes_writtern :Optional[int] = Field(default=None,description="写入文件内容的字节数")

class FileReplaceResult(BaseModel):
    filepath:str = Field(...,description="要替换的文件路径")
    replaced_count:int = Field(...,description="替换的次数")

class FileSearchResult(BaseModel):
    filepath:str = Field(...,description="要搜索的文件的路径")
    matches:List[str] = Field(...,description="匹配的内容")
    line_number:List[int] = Field(...,description="匹配的行号列表")

class FileListResult(BaseModel):
    dir_path:str = Field(...,description="要列出的文件的目录")
    files:List[str] = Field(...,description="列出的文件列表")

class FileFindResult(BaseModel):
    dir_path:str = Field(...,description="要搜索的文件的目录")
    is_find:bool = Field(...,description="是否在指定目录下找到对应的文件")
    files:Optional[List[str]] = Field(...,description="找到的文件")

class FileUploadResult(BaseModel):
    filepath:str = Field(...,description="上传文件的绝对路径")
    file_size:int = Field(...,description="上传文件的大小，单位为字节")
    success:bool = Field(...,description="是否上传成功")

class FileCheckResult(BaseModel):
    filepath:str = Field(...,description="需要检查文件的绝对路径")
    exists:bool = Field(...,description="文件是否存在")

class FileDeleteResult(BaseModel):
    filepath:str = Field(...,description="需要检查文件的绝对路径")
    is_deleted:bool = Field(...,description="文件是否删除")