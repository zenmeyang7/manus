from filelock import FileLock

from app.domain.repositories.app_config_repositories import Appconfigrepository
from app.domain.models.app_config import AppConfig,LLMConfig,AgentConfig,MCPConfig,A2AConfig
from app.application.errors.exceptions import SeverRequestError

from pathlib import Path
from typing import Optional
import logging
import yaml

logger = logging.getLogger(__name__)

class FileAppConfigRepository(Appconfigrepository):
    def __init__(self,config_path:str)->None:
        root_dir = Path.cwd()
        self._config_dir = Path.joinpath(root_dir,config_path)
        self._config_dir.parent.mkdir(parents=True,exist_ok=True)
        # 派生出一个文件锁，多个进程对同一份共享资源达到互斥访问，谁先拿到这个文件谁先访问，其他的进行等待

        self._lock_file = self._config_dir.with_suffix(".lock")

    def _create_default_config_if_not_exists(self):
        if not self._config_dir.exists():
            default_config = AppConfig(
                llm_config=LLMConfig(),
                agent_config=AgentConfig(),
                mcp_config=MCPConfig(),
                a2a_config=A2AConfig()
            )
            self.save(default_config)

    def load(self)->Optional[AppConfig]:
        self._create_default_config_if_not_exists()

        try:
            with open(self._config_dir,"r",encoding="utf-8") as f:
                data = yaml.safe_load(f)
            return AppConfig.model_validate(data) if data else None
        except Exception as e:
            logger.error(f"读取应用配置失败:{str(e)}")
            raise SeverRequestError(msg="读取应用配置失败")

    def save(self,app_config:AppConfig) -> None:
        lock = FileLock(self._lock_file,timeout=5)

        try:
            with lock:
                data_to_dump = app_config.model_dump(mode="json")

                with open(self._config_dir,"w",encoding="utf-8") as f:
                    yaml.dump(data_to_dump,f,allow_unicode=True,sort_keys=False)
        except TimeoutError:
            logger.error("无法保存配置文件")
            raise SeverRequestError("写入配置文件失败")

    