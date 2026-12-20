
from fastapi import APIRouter
from .status_routes import router
from .app_config_routes import api_config_router
from .file_routes import file_router
from .session_routes import session_router
def create_api_route()-> APIRouter:
    """创建API路由，涵盖所有的路由管理"""
    api_router = APIRouter()

    api_router.include_router(router)
    api_router.include_router(api_config_router)
    api_router.include_router(file_router)
    api_router.include_router(session_router)
    return api_router

router = create_api_route()