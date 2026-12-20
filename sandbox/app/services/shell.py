
from typing import List
import asyncio
import codecs
import getpass
import logging
import re
import shutil
import socket
import sys
from typing import Dict, Optional
logger = logging.getLogger(__name__)
import os
import uuid
from app.interface.errors.exceptions import AppException
from app.models.shell import ShellExecResult,Shell,ConsoleRecord,ShellWaitResult,ShellViewResult,ShellWriteResult,ShellKillResult
from app.interface.errors.exceptions import BadRequestException, NotFoundException
class ShellServeies:

    def __init__(self):
        self.active_shells:Dict[str,Shell] = {}

    @classmethod
    def create_session_id(cls)->str:
        session_id = uuid.uuid4()
        logger.info("shell里面的session_id创建成功")
        return str(session_id)

    @classmethod
    def _get_display_path(cls,path:str)->str:
        home_dir = os.path.expanduser("~")
        if path.startswith(home_dir):
            return path.replace(home_dir,"~")
        return path

    def _format_ps1(self,exec_dir:str)->str:
        user_name = getpass.getuser()
        host_name = socket.gethostname()
        display_dir = self._get_display_path(exec_dir)
        return f"{user_name}@{host_name}:{display_dir}"

    @classmethod
    async def _create_process(cls, exec_dir: str, command: str) -> asyncio.subprocess.Process:
        logger.debug(f"在目录{exec_dir}下使用命令{command}创建一个子进程")

        if sys.platform == "win32":
            powershell = shutil.which("powershell") or shutil.which("pwsh")
            if powershell:
                return await asyncio.create_subprocess_exec(
                    powershell,
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    command,
                    cwd=exec_dir,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                    stdin=asyncio.subprocess.DEVNULL,
                    limit=1024 * 1024,
                )
            # 没有 powershell 时回退 cmd
            return await asyncio.create_subprocess_exec(
                "cmd.exe",
                "/c",
                command,
                cwd=exec_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                stdin=asyncio.subprocess.DEVNULL,
                limit=1024 * 1024,
            )

        # POSIX 分支
        shell_exec = "/bin/bash"


        if shell_exec:
            return await asyncio.create_subprocess_exec(
                shell_exec,
                "-lc",
                command,
                cwd=exec_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                stdin=asyncio.subprocess.DEVNULL,
                limit=1024 * 1024,
            )

        return await asyncio.create_subprocess_shell(
            command,
            cwd=exec_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            stdin=asyncio.subprocess.DEVNULL,
            limit=1024 * 1024,
        )

    @classmethod
    def _remove_ansi_escape_codes(cls,text:str)->str:
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        return ansi_escape.sub("",text)

    def get_console_records(self,session_id:str)->List[ConsoleRecord]:
        if session_id not in self.active_shells:
            raise NotFoundException(f"Shell会话不存在:{session_id}")
        console_records = self.active_shells[session_id].console_records
        clean_console_records = []
        for console_record in console_records:
            clean_console_records.append(
                ConsoleRecord(
                    ps1 = console_record.ps1,
                    command = console_record.command,
                    output = self._remove_ansi_escape_codes(console_record.output)
                )
            )
        return  clean_console_records

    async def _start_output_reader(self,session_id:str,process:asyncio.subprocess.Process)->None:
        """启动写成以连续读取输出并将其存储到会话中"""
        encoding = "utf-8"

        decoder = codecs.getincrementaldecoder(encoding)(errors="replace")
        shell = self.active_shells.get(session_id)

        while True:
            if process.stdout:
                try:
                    buffer = await process.stdout.read(4096)
                    if not buffer:
                        break
                    output = decoder.decode(buffer,final=False)

                    if shell:
                        shell.output += output
                        if shell.console_records:
                            shell.console_records[-1].output += output

                except Exception as e:
                    logger.error(f"读取进程输出时错误:{str(e)}")
            else:
                break
        logger.debug(f"会话读取{session_id}的读取器已经完成")

    async def wait_for_process(self,session_id:str,seconds:Optional[int])->ShellWaitResult:
        if session_id not in self.active_shells:
            raise NotFoundException(f"Shell会话不存在:{session_id}")
        shell = self.active_shells.get(session_id)
        process = shell.process

        try:
            seconds = 120 if seconds is None or seconds<0 else seconds
            if process.returncode is None:
                logger.info("进程未完成，等待进程完成")
                await asyncio.wait_for(process.wait(),timeout=seconds)
                logger.info(f"进程已完成,返回代码为：{process.returncode}")
                return ShellWaitResult(returncode=process.returncode)
            else:
                return ShellWaitResult(returncode=process.returncode)
        except asyncio.TimeoutError:
            logger.warning(f"Shell会话进程等待超时:{seconds}s")
            raise BadRequestException(f"Shell会话等待超时:{seconds}s")
        except Exception as e:
            logger.warning(f"Shell会话进程等待出错:{str(e)}")
            raise BadRequestException(f"Shell会话等待出错:{str(e)}")


    async def view_shell(self,session_id:str,console:bool = False) -> ShellViewResult:
        if session_id not in self.active_shells:
            raise NotFoundException(f"Shell会话不存在:{session_id}")

        shell = self.active_shells[session_id]
        raw_output = shell.output
        clean_output = self._remove_ansi_escape_codes(raw_output)
        if console:
            console_records = self.get_console_records(session_id)
        else:
            console_records = []

        return ShellViewResult(
            session_id=session_id,
            output = clean_output,
            console_records = console_records
        )


    async def exec_command(
            self,
            session_id:str,
            exec_dir:str,
            command:str
    )->ShellExecResult:
        logger.info(f"正在会话{session_id}中执行命令")
        if not os.path.exists(exec_dir):
            logger.error(f"{exec_dir}目录不存在")
            return BadRequestException(msg = f"当前目录不存在:{exec_dir}")

        try:
            ps1 = self._format_ps1(exec_dir)
            if session_id not in self.active_shells:
                process = await self._create_process(exec_dir,command)
                self.active_shells[session_id] = Shell(
                    process=process,
                    exec_dir=exec_dir,
                    output="",
                    console_records=[ConsoleRecord(ps1=ps1,command=command,output="")]
                )
                asyncio.create_task(self._start_output_reader(session_id,process))
            else:
                shell = self.active_shells.get(session_id)
                old_process = shell.process
                # 为None时是在正常运行,为0时是正常结束
                if old_process.returncode is None:
                    try:
                        old_process.terminate()
                        await asyncio.wait_for(old_process.wait(),timeout=1)
                    except Exception as e:
                        logger.warning(f"强制终止shell中的进程{session_id}失败")
                        old_process.kill()

                process = await self._create_process(exec_dir,command)
                shell.process = process
                shell.exec_dir = exec_dir
                shell.output = ""
                shell.console_records.append(ConsoleRecord(ps1=ps1,command=command,output=""))
                asyncio.create_task(self._start_output_reader(session_id,process))

            try:
                logger.debug(f"正在等待会话中的进程完成:{session_id}")
                wait_result = await self.wait_for_process(session_id,seconds=5)
                if wait_result.returncode is not None:
                    logger.debug(f"shell会话进程已结束")
                    view_result = await self.view_shell(session_id)

                    return ShellExecResult(
                        session_id=session_id,
                        command=command,
                        status="completed",
                        returncode=wait_result.returncode,
                        output = view_result.output
                    )
                
            except BadRequestException as _:
                logger.warning(f"进程在会话超时后仍然在运行:{session_id}")

            except Exception as e:
                logger.warning(f"进程在等待超时中出错:{str(e)}")

            return ShellExecResult(
                session_id=session_id,
                command=command,
                status="running"
            )

        except Exception as e:
            logger.error(f"命令执行失败:{str(e)}",exc_info=True)

    async def write_to_process(
            self,
            session_id:str,
            input_text:str,
            press_key:bool 
    )->ShellWriteResult:
        if session_id not in self.active_shells:
            logger.error(f"Shell会话不存在")
            raise NotFoundException(f"Shell会话不存在:{session_id}")

        shell = self.active_shells[session_id]
        process = shell.process
        try:
            if process.returncode is not None:
                logger.error(f"子进程已经结束，无法写入:{input_text}")
                raise BadRequestException("子进程已经结束，无法写入")
            encoding = "utf-8"
            line_ending = "\n"
            text_to_input = input_text
            if press_key:
                text_to_input +=line_ending
            input_data = text_to_input.encode(encoding)
            log_text = input_text + ("\n"if press_key else "")
            shell.output +=log_text
            if shell.console_records:
                shell.console_records[-1].output+=log_text
            process.stdin.write(input_data)
            await process.stdin.drain()
            logger.info("成功向子进程写入数据")
            return ShellWriteResult(status="success")
        except UnicodeError as e:
            logger.error(f"编码错误:{str(e)}")
            raise AppException(f"编码错误:{str(e)}")
        except Exception as e:
            logger.error("向子进程写入数据出错")
            raise AppException("向子进程写入数据出错")

    async def kill_process(self,session_id:str)->ShellKillResult:
        if session_id not in self.active_shells:
            logger.error(f"Shell会话不存在")
            raise NotFoundException(f"Shell会话不存在:{session_id}")
        shell = self.active_shells[session_id]
        process = shell.process
        try:
            if process.returncode is None:

                process.terminate()
                try:
                    await asyncio.wait_for(process.wait(),timeout=3)
                except asyncio.TimeoutError as _:
                    logger.warning(f"尝试强制关闭:{session_id}")
                    process.kill()
                return ShellKillResult(status="success",returncode=process.returncode)
            else:
                logger.infor(f"进程已经结束无需关闭,返回代码为:{process.returncode}")
                return ShellKillResult(status="success",returncode=process.returncode)
        except Exception as e:
            logger.error(f"关闭进程失败:{str(e)}",exc_info=True)
            raise AppException(f"关闭进程失败:{str(e)}")