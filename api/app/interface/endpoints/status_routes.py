from typing import List
import logging
from fastapi import APIRouter,Depends
from app.interface.schemas import Response
from app.domain.models.health_status import HealthStatus

from app.application.service.status_servies import StatusService
from app.interface.service_dependencies import get_status_server

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/status",tags=["状态模块"])

@router.get(path="",response_model=Response[List[HealthStatus]],summary="系统健康检查")
async def get_status(
    status_servies:StatusService = Depends(get_status_server)
)->Response:
    """系统健康检查：检查postgres/redis/fastapi/cos等服务"""
    status = await status_servies.check_all()
    if any(item.status == "error" for item in status):
        return Response.fail(503,"系统存在服务异常",status)
    return Response.success(msg="系统健康检查成功",data=status)
    # todo:等待服务补齐后补全代码
