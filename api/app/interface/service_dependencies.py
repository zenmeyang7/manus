from fastapi import Depends

from app.domain.repositories.uow import IUnitOfWork
from app.application.service.agent_service import AgentService
from app.application.service.app_config_servies import Appconfigserveis
from app.application.service.file_services import FileService
from app.application.service.session_service import SessionService
from app.domain.repositories.session_repositories import SessionRepository
from app.infrastructure.external.json_parser.repair_json_parser import RepairJSONParser
from app.infrastructure.external.llm.openai_llm import OpenAILLM
from app.infrastructure.external.sandbox.docker_sandbox import DockerSandbox
from app.infrastructure.external.search.search_engine import BingSearchEngine
from app.infrastructure.external.task.redis_stream_task import RedisStreamTask
from app.infrastructure.repositories.db_file_repository import DBFileRepository
from app.infrastructure.repositories.file_app_config_repository import FileAppConfigRepository
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.repositories.session_repository import DBSessionRepository
from app.infrastructure.storage.cos import Cos, get_cos
from app.infrastructure.storage.redis import get_redis,RedisClient
from app.infrastructure.storage.postgres import get_db_session, get_uow
from app.application.service.status_servies import StatusService
from app.infrastructure.external.health_checker.progres_health_checker import PostgresHealthChecker
from app.infrastructure.external.health_checker.redis_health_checker import RedisHealthChecker
from app.infrastructure.external.file_storage.cos_file_storage import CosFileStorage
from core.config import get_settings

from functools import lru_cache

settings = get_settings()

@lru_cache
def get_app_config_server() -> Appconfigserveis:

    app_repository = FileAppConfigRepository(settings.app_config_path)

    return Appconfigserveis(app_repository)

def get_status_server(
    db_session:AsyncSession = Depends(get_db_session),
    redis_client:RedisClient = Depends(get_redis)                     
                      )->StatusService:
    
    postgres_checker = PostgresHealthChecker(db_session)
    redis_checker = RedisHealthChecker(redis_client)

    return StatusService([postgres_checker,redis_checker])

@lru_cache
def get_file_server(
    cos:Cos = Depends(get_cos),
)->FileService:
    file_storage = CosFileStorage(bucket=settings.cos_budget,cos=cos,uow_factory=get_uow)
    return FileService(uow_factory=get_uow,file_storage=file_storage)
    

@lru_cache
def get_session_server(
)->SessionService:
    return SessionService(get_uow,DockerSandbox)

def get_session_repository(
    db_session:AsyncSession = Depends(get_db_session)
)->DBSessionRepository:
    return DBSessionRepository(db_session)

def get_agent_service(
    cos:Cos = Depends(get_cos),
):
    app_config_repository = FileAppConfigRepository(config_path=settings.app_config_path)
    app_config = app_config_repository.load()

    llm = OpenAILLM(llm_config=app_config.llm_config)
    file_storage = CosFileStorage(
        bucket=settings.cos_budget,
        cos=cos,
        uow_factory=get_uow
    )

    return AgentService(
        llm=llm,
        agent_config=app_config.agent_config,
        mcp_config=app_config.mcp_config,
        a2a_config=app_config.a2a_config,
        sandbox_cls=DockerSandbox,
        task_cls=RedisStreamTask,
        json_parser=RepairJSONParser(),
        search_engine=BingSearchEngine(),
        file_storage=file_storage,
        uow_factory=get_uow
    )