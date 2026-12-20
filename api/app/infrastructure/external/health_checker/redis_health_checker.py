from app.infrastructure.storage.redis import RedisClient
from app.domain.externals.health_checker import Healthchecker
from app.domain.models.health_status import HealthStatus

import logging
logger = logging.getLogger(__name__)


class RedisHealthChecker(Healthchecker):
    def __init__(self,redis_client:RedisClient):
        self._redis_client = redis_client

    async def check(self)->HealthStatus:
        try:
            if await self._redis_client.client.ping():
                return HealthStatus(servies="redis",status="ok")
            else:
                return HealthStatus(
                                servies="Redis",
                                status="error",
                                details = "Redis服务ping失败s"
                            )
        except Exception as e:
            logger.error(f"Redis健康检查失败:{str(e)}")
            return HealthStatus(
                servies="Redis",
                status="error",
                details = str(e)
            )