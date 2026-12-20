from functools import lru_cache
from app.services.shell import ShellServeies
from app.services.file import FileService
from app.services.supervisor import SupervisorService

@lru_cache
def get_shell_server()-> ShellServeies:
    return ShellServeies()

@lru_cache
def get_file_server()->FileService:
    return FileService()

@lru_cache
def get_supervisor_server()->SupervisorService:
    return SupervisorService()