from app.domain.models.health_status import HealthStatus
from typing import Protocol

class Healthchecker(Protocol):
    async def check(self)->HealthStatus:
        """检查服务器的状态"""
    ...