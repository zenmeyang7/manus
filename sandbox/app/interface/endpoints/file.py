import os

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from app.models.file import (
    FileCheckResult,
    FileDeleteResult,
    FileReadResult,
    FileUploadResult,
 FileWriteResult,
 FileReplaceResult,
 FileSearchResult,
 FileFindResult,
 FileListResult
)
from app.interface.schema.base import Response
from app.interface.schema.file import( FileCheckRequest, FileDeleteRequest, ReadFileRequest,
WriteFileRequest,
ReplaceFileRequest,
SearchFileRequest,
ListFileRequest,
FindFileRequest
)
from app.services.file import FileService
from app.interface.servies_dependence import get_file_server
file_router = APIRouter(prefix="/file",tags=["file"])

@file_router.post(
    path="/read-file",
    response_model = Response[FileReadResult]
)
async def read_file(
    request:ReadFileRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileReadResult]:
    result =  await file_server.read_file(
        filepath=request.filepath,
        start_line = request.start_line,
        end_line = request.end_line,
        sudo = request.sudo,
        max_length = request.max_length
    )
    return Response.success(
        msg="文件读取成功",
        data = result
    )

@file_router.post(
    path="/write-file",
    response_model = Response[FileWriteResult]
)
async def write_file(
    request:WriteFileRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileWriteResult]:
    result = await file_server.write_file(
        filepath = request.filepath,
        content = request.content,
        append = request.append,
        leading_newline = request.leading_newline,
        trailing_newline = request.trailing_newline,
        sudo = request.sudo
    )
    return Response.success(msg="文件写入成功",data = result)

@file_router.post(
    path = "/replace-file",
    response_model = Response[FileReplaceResult],
)
async def replace_file(request:ReplaceFileRequest,
                       file_server:FileService=Depends(get_file_server))->Response[FileReplaceResult]:
    result = await file_server.replace_file(
        filepath = request.filepath,
        old_str = request.old_str,
        new_str = request.new_str,
        sudo = request.sudo
    )
    return Response.success(
        msg = "文件里面的字符替换成功",
        data = result
    )

@file_router.post(
    path = "/search-file",
    response_model = Response[FileSearchResult]
)
async def search_file(
    request:SearchFileRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileSearchResult]:
    result = await file_server.search_file(
        filepath = request.filepath,
        regex = request.regex,
        sudo = request.sudo
    )
    return Response.success(
        msg="找到文件内相匹配的内容",
        data = result
    )

@file_router.post(
    path="/list-file",
    response_model = Response[FileListResult]
)
async def list_file(
    request:ListFileRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileListResult]:
    result = await file_server.list_file(
        dir_path = request.dir_path
    )
    return Response.success(
        msg="成功找到并列出文件",
        data = result
    )

@file_router.post(
    path="/find-file",
    response_model = Response[FileFindResult]
)
async def find_file(
    request:FindFileRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileFindResult]:
    result = await file_server.find_file(
        dir_path= request.dir_path,
        glob_pattern = request.glob_pattern
    )
    return Response.success(
        msg = "成功找到对应的文件",
        data = result
    )

@file_router.post(
    path = "/upload-file",
    response_model = Response[FileUploadResult]
)
async def upload_file(
    file:UploadFile = File(...),
    filepath:str = Form(None),
    file_server:FileService = Depends(get_file_server)
)->Response[FileUploadResult]:
    if not filepath:
        filepath = f"/tmp/{file.filename}"
    result = await file_server.upload_file(file=file,filepath=filepath)
    return Response(
        msg="文件上传成功",
        data = result
    )

@file_router.get(
    path = "/download-file"
)
async def download(
    filepath:str,
    file_server:FileService = Depends(get_file_server)
)->FileResponse:
    await file_server.ensure_file(filepath)
    filename = os.path.basename(filepath)

    return FileResponse(
        path = filepath,
        filename = filename,
        media_type="application/octet-stream",
    )

@file_router.post(
    path = "/check-file-exists",
    response_model = Response[FileCheckResult]
)
async def check_file_exists(
    request:FileCheckRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileCheckResult]:
    result = await file_server.check_file(request.filepath)

    
    return Response(
        msg = "文件存在" if result.exists else "文件不存在",
        data = result
    )

@file_router.post(
    path = "/delete-file",
    response_model = Response[FileDeleteResult]
)
async def delete_file(
    request:FileDeleteRequest,
    file_server:FileService = Depends(get_file_server)
)->Response[FileDeleteResult]:
    result = await file_server.delete_file(request.filepath)
    return Response(
        msg = "文件已经删除" if result.is_deleted else "文件删除错误",
        data = result
    )