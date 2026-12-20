"""
文件存储桶：存储到cos
"""
from typing import BinaryIO, Protocol

from fastapi import UploadFile
from sqlalchemy import Tuple

from app.domain.models.file import File

class FileStorage(Protocol):
    """文件存储桶，存储和删除文件，用腾讯云的COS"""
    async def upload_file(self,upload_file:UploadFile)->File:
        ...

    async def download_file(self,file_id:str)->Tuple[BinaryIO,File]:
        ...