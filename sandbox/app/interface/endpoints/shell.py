import os

from fastapi import APIRouter,Depends
from app.interface.schema.shell import ExecCommandRequest,ViewShellRequest,WaitForProcessRequest,WriteToProcessRequest,KillProcessRequest
from app.interface.schema.base import Response
from app.interface.servies_dependence import get_shell_server
from app.services.shell import ShellServeies
from app.models.shell import ShellExecResult,ShellViewResult,ShellWaitResult,ShellWriteResult,ShellKillResult
from app.interface.errors.exceptions import BadRequestException
shell_router = APIRouter(prefix="/shell",tags=["shell"])

@shell_router.post(
    path = "/exec-command",
    response_model=Response[ShellExecResult],
)
async def exec_command(
    request:ExecCommandRequest,
    shell_server:ShellServeies = Depends(get_shell_server)
)->Response[ShellExecResult]:
    if not request.session_id:
        request.session_id = shell_server.create_session_id()
    if not request.exec_dir or request.exec_dir == "":
        request.exec_dir = os.path.expanduser("~")
    result = await shell_server.exec_command(
        session_id = request.session_id,
        exec_dir = request.exec_dir,
        command = request.command
    )
    return Response(data = result)

@shell_router.post(
    path="/view-shell",
    response_model=Response[ShellViewResult],
)
async def view_shell(request:ViewShellRequest,
                     shell_server:ShellServeies = Depends(get_shell_server)
                     )->Response[ShellViewResult]:
    if not request.session_id:
        raise BadRequestException("Shell会话ID为空,请核实后重试")
    result = await shell_server.view_shell(
        session_id=request.session_id,
        console = request.console
    )
    return Response(data=result)

@shell_router.post(
    path = "/wait-for-process",
    response_model = Response[ShellWaitResult]
)
async def wait_for_process(request:WaitForProcessRequest,
                shell_server:ShellServeies = Depends(get_shell_server))->Response[WaitForProcessRequest]:
    if not request.session_id:
        raise BadRequestException("Shell会话ID为空,请核实后重试")
    result = await shell_server.wait_for_process(session_id=request.session_id,seconds=request.seconds)
    return Response(data=result)

@shell_router.post(
    path="/write-to-process",
    response_model = Response[ShellWriteResult]
)
async def write_to_process(
    request:WriteToProcessRequest,
    shell_server:ShellServeies = Depends(get_shell_server)
)->Response[ShellWriteResult]:
    if not request.session_id:
        raise BadRequestException("Shell会话ID为空,请核实后重试")

    result = await shell_server.write_to_process(
        session_id= request.session_id,
        input_text = request.input_text,
        press_key = request.press_key
    )
    return Response.success(
        msg="向进程写数据",
        data=result
    )

@shell_router.post(
    path="/kill-process",
    response_model=Response[ShellKillResult]
)
async def kill_process(
    request:KillProcessRequest,
    shell_server:ShellServeies = Depends(get_shell_server)
)->Response[ShellKillResult]:
    if not request.session_id:
        raise BadRequestException("Shell会话ID为空,请核实后重试")
    result = await shell_server.kill_process(request.session_id)
    return Response.success(
        msg="进程终止" if result.status == "terminated" else "进程结束",
        data=result
    )