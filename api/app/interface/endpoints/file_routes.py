from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
import urllib

from app.application.service.file_services import FileService
from app.interface.schemas import Response
from app.interface.service_dependencies import get_file_server
from app.domain.models.file import File as FileInfo

file_router = APIRouter(prefix="/files",tags=["文件模块"])

@file_router.post(
    path="",
    response_model=Response[FileInfo],
    summary="对话文件上传接口",
    description="在对话接口钟，上传文件到cos对象存储和沙箱"
)
async def upload_file(
        file:UploadFile = File(...),
        file_service:FileService = Depends(get_file_server)
        )->Response[FileInfo]:
    fileinfo = await file_service.upload_file(file)
    return Response.success(
        msg="上传文件成功",
        data = fileinfo,
    )

@file_router.post(
    path="/{file_id}",
    response_model=Response[FileInfo],
    summary="获取文件信息接口",
    description="获取指定会话中对应文件的基础信息"
)
async def get_file_info(
    file_id:str,
    file_service:FileService = Depends(get_file_server)
)->Response[FileInfo]:
    fileinfo = await file_service.get_file_info(file_id)
    return Response.success(
        msg="获取文件信息成功",
        data=fileinfo
    )

@file_router.get(
    path="/{file_id}/delete",
    description="从沙箱or对象存储中下载指定的文件到本地",
)
async def download_file(
    file_id:str,
    file_service:FileService = Depends(get_file_server)
)->StreamingResponse:
    file_data,fileinfo = await file_service.download_file(file_id)

    encoded_filename = urllib.parse.quote(fileinfo.filename)

    return StreamingResponse(
        content = file_data,
        media_type=fileinfo.mime_type,
        headers={
            "Content-Disposition":f"attachment;filename*=utf-8''{encoded_filename}",
            "Content-length":str(fileinfo.size),
        }
    )

