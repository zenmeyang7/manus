import glob
import os
import re
import sys
import asyncio
from typing import Optional
import logging

from fastapi import UploadFile
from app.models.file import FileCheckResult, FileDeleteResult, FileReadResult,FileWriteResult,FileReplaceResult,FileSearchResult,FileFindResult,FileListResult,FileUploadResult
from app.interface.errors.exceptions import (NotFoundException,
                                             BadRequestException,
                                             AppException)
logger = logging.getLogger(__name__)
class FileService:
    "文件系统服务"
    @classmethod
    async def read_file(
        cls,
        filepath:str,
        start_line:Optional[int] = None,
        end_line :Optional[int] = None,
        sudo:bool = False,
        max_length:int= 10000
    )->FileReadResult:
        if not os.path.exists(filepath) and not sudo:
            logger.error(f"要读取的文件不存在或者无权限:{filepath}")
            raise NotFoundException(f"要读取的文件不存在或者无权限:{filepath}")
        encoding ="utf-8"

        if sudo and sys.platform !="win32":
            command = f"sudo cat '{filepath}'"
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout,stderr = await process.communicate()
            if process .returncode !=0:
                raise  BadRequestException(f"阅读文件失败")

            content = stdout.decode(encoding,errors="replace")

        else:
            def async_read_file()->str:
                try:
                    with open(filepath,"r",encoding="utf-8") as f:
                        return f.read()
                except Exception as e:
                    raise AppException(msg=f"文件读取失败:{str(e)}")
            content = await asyncio.to_thread(async_read_file)

        if start_line is not None or end_line is not None:
            lines = content.splitlines()
            start = start_line if start_line is not None else 0
            end = end_line if end_line is not None else len(lines)
            content = "\n".join(lines[start:end])

        if max_length is not None and 0<max_length<len(content):
            content = content[:max_length]+"(truncated)"
        return FileReadResult(
            filepath=filepath,
            content=content
        )

    @classmethod
    async def write_file(
        cls,
        filepath:str,
        content:str,
        append:bool = False,
        leading_newline:bool = False,
        trailing_newline:bool = False,
        sudo:bool = False
    )->FileWriteResult:
        try:
            if leading_newline:
                content = "\n"+content
            if trailing_newline:
                content = content+"\n"
            if sudo and sys.platform !="win32":
                mode = ">>" if append else ">"
                temp_file = f"/tmp/file_write_{os.getpid()}.tmp"
                def async_write_temp_file()->int:
                    with open(temp_file,"w",encoding="utf-8") as f:
                        f.write(content)
                    return len(content.encode("utf-8"))
                bytes_written = await asyncio.to_thread(async_write_temp_file)
                command = f"sudo bash -c \" cat {temp_file}{mode}{filepath}\""
                process = await asyncio.create_subprocess_shell(
                    command,
                    stdout = asyncio.subprocess.PIPE,
                    stderr = asyncio.subprocess.PIPE
                )
                stdout,stderr = await process.communicate()
                if process.returncode !=0:
                    raise BadRequestException(f"文件写入内容失败")
                os.unlink(temp_file)
            else:
                os.makedirs(os.path.dirname(filepath),exist_ok=True)
                def async_write_file()->int:
                    write_mode = "r" if append else "w"
                    with open(filepath,write_mode,encoding="utf-8") as f:
                        return f.write(content)
                bytes_written = await asyncio.to_thread(async_write_file)
            return FileWriteResult(
                filepath=filepath,
                bytes_writtern=bytes_written
            )
        except Exception as e:
            if isinstance(e,BadRequestException):
                raise
            raise AppException(f"文件写入失败:{str(e)}")

    async def replace_file(
            self,
            filepath:str,
            old_str:str,
            new_str:str,
            sudo:bool = False
    )->FileReplaceResult:
        file_read_result = await self.read_file(filepath=filepath,sudo=sudo)
        content = file_read_result.content
        replace_count = content.count(old_str)
        if replace_count == 0:
            return FileReplaceResult(filepath=filepath,replaced_count=replace_count)

        new_content = content.replace(old_str,new_str)

        await self.write_file(filepath=filepath,content=new_content,sudo=sudo)

        return FileReplaceResult(
            filepath=filepath,
            replaced_count=replace_count
        )

    async def search_file(
            self,
            filepath:str,
            regex:str,
            sudo:bool = False
    )->FileSearchResult:
        file_read_result = await self.read_file(filepath=filepath,sudo=sudo)
        content = file_read_result.content

        lines = content.splitlines()
        matches= []
        line_numbers = []
        try:
            pattern = re.compile(regex)
        except Exception as e:
            raise BadRequestException(f"传递正则表达式{regex}出错:{str(e)}")

        def async_matched():
            nonlocal matches,line_numbers
            for idx,line in enumerate(lines):
                if pattern.match(line):
                    matches.append(line)
                    line_numbers.append(idx)

        await asyncio.to_thread(async_matched)
        return FileSearchResult(
            filepath=filepath,
            matches=matches,
            line_number=line_numbers
        )

    @classmethod
    async def list_file(cls,dir_path:str,sudo:bool=False)->FileListResult:
        if not os.path.exists(dir_path):
            raise NotFoundException(f"未找到对应的查找目录:{dir_path}")
        
        def list_file():
            files = os.listdir(dir_path)
            return files

        files = await asyncio.to_thread(list_file)

        return FileListResult(
            dir_path=dir_path,
            files = files
        )

    @classmethod
    async def find_file(
            cls,
            dir_path:str,
            glob_pattern:str
    )->FileFindResult:
        if not os.path.exists(dir_path):
            raise NotFoundException(f"当前1文件夹不存在:{dir_path}")
        def async_glob():
            search_pattern = os.path.join(dir_path,glob_pattern)
            return glob.glob(search_pattern,recursive=True)
        files = await asyncio.to_thread(async_glob)
        return FileFindResult(
            dir_path=dir_path,
            is_find = True,
            files = files
        )

    @classmethod
    async def upload_file(cls,file:UploadFile,filepath:str)->FileUploadResult:
        try:
            #分块上传
            chunk_size = 1024*8
            file_size = 0
            os.makedirs(os.path.dirname(filepath),exist_ok=True)

            def async_write_file():
                nonlocal file_size
                with open(filepath,"wb") as f:
                    while True:
                        chunk = file.file.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        file_size += len(chunk)

            await asyncio.to_thread(async_write_file)
            return FileUploadResult(
                filepath=filepath,
                file_size = file_size,
                success = True
            )

        except Exception as e:
            logger.error(f"上传沙箱失败")
            raise AppException(f"上传沙箱失败")

    @classmethod
    async def ensure_file(cls,filepath:str)->None:
        if not os.path.exists(filepath):
            raise NotFoundException(f"该文件未找到:{filepath}")

    @classmethod
    async def check_file(cls,filepath:str)->FileCheckResult:
        if os.path.exists(filepath):
            return FileCheckResult(filepath=filepath,exists=True)
        return FileCheckResult(filepath=filepath,exists=False)

    async def delete_file(self,filepath:str)->FileDeleteResult:
        self.ensure_file(filepath)

        try:
            os.remove(filepath)
            return FileDeleteResult(filepath=filepath,is_deleted=True)
        except Exception as e:
            logger.error(f"删除文件{filepath}失败:{str(e)}")
            raise AppException(f"删除文件{filepath}失败:{str(e)}")
        