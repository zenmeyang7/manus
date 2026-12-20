from app.domain.models.app_config import AppConfig
from typing import Optional,Protocol

class Appconfigrepository(Protocol):
    def load(self) -> Optional[AppConfig]:
        """加载应用的配置"""
        ...
    def save(self,app:AppConfig)->None:
        """保存应用配置/更新应用配置"""
        
