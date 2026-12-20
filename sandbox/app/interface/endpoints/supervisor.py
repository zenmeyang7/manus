from typing import List

from fastapi import APIRouter,Depends

from app.interface.schema.base import Response
from app.models.supervisor import ProcessInfo, SupervisorActionResult
from app.services.supervisor import SupervisorService
from app.interface.servies_dependence import get_supervisor_server

supervisor_router = APIRouter(prefix="/supervisor",tags=["supervisor"])

@supervisor_router.get(
    path="/status",
    response_model=Response[List[ProcessInfo]]
)
async def get_status(
    supervisor_services:SupervisorService = Depends(get_supervisor_server)
)->Response[List[ProcessInfo]]:
    result = await supervisor_services.get_all_processes()
    return Response.success(
        msg="获取沙箱所有进程",
        data = result
    )

@supervisor_router.post(
    path="/stop-all-process",
    response_model=Response[SupervisorActionResult]
)
async def stop_all_process(
    supervisor_services:SupervisorService = Depends(get_supervisor_server)
)->Response[SupervisorActionResult]:
    # 停止管理的进程，而不是是supervisor本身
    result = await supervisor_services.stop_all_process()
    return Response.success(
        msg="停止supervisor所有进程服务",
        data=result
    )

@supervisor_router.post(
    path="/shutdown",
    response_model=Response[SupervisorActionResult]
)
async def shutdown(
    supervisor_services:SupervisorService = Depends(get_supervisor_server)
)->Response[SupervisorActionResult]:
    # 关闭supervisor
    result = await supervisor_services.shutdown()
    return Response.success(
        msg="supervisor服务关闭成功",
        data=result
    )

@supervisor_router.post(
    path="/restart",
    response_model=Response[SupervisorActionResult]
)
async def restart(
    supervisor_services:SupervisorService = Depends(get_supervisor_server)
)->Response[SupervisorActionResult]:
    result = await supervisor_services.restart()
    return Response.success(
        msg="重启supervisor服务进程成功",
        data=result
    )

