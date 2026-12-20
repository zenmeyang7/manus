from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.domain.externals.health_checker import Healthchecker
from app.domain.models.health_status import HealthStatus

import logging
logger = logging.getLogger(__name__)


class PostgresHealthChecker(Healthchecker):
    def __init__(self,db_session:AsyncSession):
        self._db_session = db_session

    async def check(self)->HealthStatus:
        try:
            await self._db_session.execute(text("SELECT 1"))
            return HealthStatus(servies="postgres",status="ok")
        except Exception as e:
            logger.error(f"Postgres健康检查失败:{str(e)}")
            return HealthStatus(
                servies="postgres",
                status="error",
                details = str(e)
            )