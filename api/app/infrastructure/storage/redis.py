import logging

logger = logging.getLogger(__name__)

from functools import lru_cache

from redis.asyncio import Redis
from core.config import get_settings

class RedisClient:
    """Redis客户端"""
    def __init__(self):
        self._client:Redis|None =None
        self._settings = get_settings()

    async def init(self) -> None:
        "完成客户端的初始化"
        # 判断客户端是否存在
        if self._client:
            logger.warning("Redis客户端已经初始化，无需重复操作")

        try:
            self._client=Redis(
                host = self._settings.redis_host,
                port = self._settings.redis_port,
                db = self._settings.redis_db,
                password = self._settings.redis_password,
                decode_responses=True
            )

            # 测试连接Redis
            await self._client.ping()
            logger.info("Redis客户端初始化成功")
        except Exception as e:
            logger.error(f"初始化Redis客户端失败:{str(e)}")

    async def shundown(self)->None:
        """关闭Redis执行的操作"""
        if self._client:
            await self._client.aclose()
            self._client =None
            logger.info("Redis客户端成功关闭")
        #清楚缓存
        get_redis.cache_clear()

    @property
    def client(self) -> Redis:
        if self._client is None:
            raise RuntimeError("Redis客户端未初始化，获取客户端失败")
        return self._client

@lru_cache
def get_redis() -> RedisClient:

    return RedisClient()