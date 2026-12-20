from typing import Optional

from pydantic import BaseModel,Field

class ReadFileRequest(BaseModel):
    filepath:str = Field(...,description="要读取文件的绝对路径")
    start_line:Optional[int] = Field(default=None)
    end_line:Optional[int] = Field(default=None)
    sudo:Optional[bool] = Field(default=False)
    max_length:Optional[int] = Field(default=10000)

class WriteFileRequest(BaseModel):
    filepath:str = Field(...,description="要读取文件的绝对路径")
    content:str = Field(...,description="要写入的内容")
    append:Optional[bool] = Field(default=False,description="(可选)是否使用追加模式")
    leading_newline:Optional[bool] = Field(default=False,description="(可选)是否在内容前面加换行")
    trailing_newline:Optional[bool] = Field(default=False,description="(可选)是否在内容后面加换行")
    sudo:Optional[bool] = Field(default=False)

class ReplaceFileRequest(BaseModel):
    filepath:str = Field(...,description="要读取文件的绝对路径")
    old_str:str = Field(...,description="被替换的字段")
    new_str:str = Field(...,description="要替换的字符")
    sudo:Optional[bool] = Field(default=False)

class SearchFileRequest(BaseModel):
    filepath:str = Field(...,description="要读取文件的绝对路径")
    regex:str = Field(...,description="要匹配的正则表达式")
    sudo:Optional[bool] = Field(default=False)

class ListFileRequest(BaseModel):
    dir_path:str = Field(...,description="要列出的文件的目录")

class FindFileRequest(BaseModel):
    dir_path:str = Field(...,description="要搜索的文件的目录")
    glob_pattern:str = Field(...,description="使用glob语法通配符的文件名模式")

class FileCheckRequest(BaseModel):
    filepath:str = Field(...,description="要检查是否存在的绝对路径")

class FileDeleteRequest(BaseModel):
    filepath:str = Field(...,description="要删除文件的绝对路径")