from typing import List
from app.domain.externals.health_checker import Healthchecker
from app.domain.models.health_status import HealthStatus

import asyncio

class StatusService:
    """状态服务用于检查系统的服务状态"""
    def __init__(self,checkers:List[Healthchecker]):
        self._checkers = checkers

    async def check_all(self) -> List[HealthStatus]:
        """并行处理所有的服务状态检查"""
        results = await asyncio.gather(
            *( checker.check() for checker in self._checkers),
            return_exceptions=True
        )
        # 处理可能发生的异常
        processed_results = []
        for res in results:
            if isinstance(res,Exception):
                 processed_results.append(HealthStatus(
                     servies="未知服务",
                     status = "error",
                     details=f"未知检查器发生错误:{str(res)}",
                 ))
            else:
                processed_results.append(res)
        return processed_results
            