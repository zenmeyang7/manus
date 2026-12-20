
from typing import BinaryIO

from fastapi import UploadFile
from sqlalchemy import Tuple

from app.domain.externals.file_storage import FileStorage
from app.domain.models.file import File
from app.application.errors.exceptions import NotFoundError
from app.domain.repositories.uow import IUnitOfWork

class FileService:
    def __init__(
            self,
            uow_factory:callable[[],IUnitOfWork],
            file_storage:FileStorage,
    )->None:
        self.file_storage = file_storage
        self._uow_factory = uow_factory
        self._uow = uow_factory()

    async def upload_file(self,upload_file:UploadFile)->File:
        return await self.file_storage.upload_file(upload_file)

    async def get_file_info(self,file_id:str)->File:
        async with self._uow:
            file = await self._uow.file.get_by_id(file_id)
        if not file:
            raise NotFoundError(f"该文件{file_id}未找到")

        return file
    async def download_file(self,file_id:str)->Tuple[BinaryIO,File]:
        return await self.file_storage.download_file(file_id)