from fastapi import APIRouter

from . import file,shell,supervisor

def create_routes()->APIRouter:
    api_router = APIRouter()

    api_router.include_router(file.file_router)
    api_router.include_router(shell.shell_router)
    api_router.include_router(supervisor.supervisor_router)

    return api_router

router = create_routes()