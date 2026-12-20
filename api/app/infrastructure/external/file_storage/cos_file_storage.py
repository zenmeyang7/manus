from datetime import datetime
import os
from typing import BinaryIO
import uuid

from fastapi import UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import Tuple

from app.domain.externals.file_storage import FileStorage
from app.domain.models.file import File
from app.domain.repositories.uow import IUnitOfWork
from app.infrastructure.storage.cos import Cos
import logging
logger = logging.getLogger(__name__)

class CosFileStorage(FileStorage):
    def __init__(self,
                bucket:str,
                cos:Cos,
                uow_factory:callable[[],IUnitOfWork],
                 )->None:
        self.bucket=bucket
        self.cos = cos
        self._uow_factory = uow_factory
        self._uow = uow_factory()

    async def upload_file(self,upload_file:UploadFile)->File:
        try:
            file_id = str(uuid.uuid4())
            _,file_extension = os.path.splitext(upload_file.filename)
            if not file_extension:
                file_extension = ""
            date_path = datetime.now().strftime("%Y/%m/%d")
            cos_key = f"{date_path}/{file_id}{file_extension}"
            await run_in_threadpool(
                self.cos.client.put_object,
                Bucket=self.bucket,
                Body=upload_file.file,
                Key=cos_key
            )
            file=File(
                id=file_id,
                filename=upload_file.filename,
                key=cos_key,
                extension=file_extension,
                mime_type=upload_file.content_type or "",
                size = upload_file.size,
            )
            async with self._uow:
                await self._uow.file.save(file)
            return file
        

        except Exception as e:
            logger.exception(f"上传文件失败:{str(e)}")
            raise RuntimeError(f"上传文件失败:{str(e)}")

    async def download_file(self,file_id:str)->Tuple[BinaryIO,File]:
        try:
            async with self._uow:
                file = await self._uow.file.get_by_id(file_id)
            if not file:
                raise ValueError(f"该文件不存在")
            response = await run_in_threadpool(
                self.cos.client.get_object,
                Bucket=self.bucket,
                Key=file.key
            )
            return response["Body"],file
        except Exception as e:
            logger.error(f"下载文件{file_id}失败")
            raise