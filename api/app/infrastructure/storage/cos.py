import logging 
from typing import Optional
from functools import lru_cache

from core.config import get_settings
from qcloud_cos import  CosS3Client,CosConfig

logger = logging.getLogger(__name__)

class Cos:
    def __init__(self):
        self._settings = get_settings()
        self._client :Optional[CosS3Client] = None

    async def init(self) -> None:
        if self._client:
            logger.warning("COS腾讯云对象已经初始化无需重复操作")
            return
        try:
            config = CosConfig(
                Region=self._settings.cos_regin,
                Secret_id=self._settings.cos_secret_id,
                Secret_key=self._settings.cos_secret_key,
                Scheme=self._settings.cos_scheme,
                # Domain为空字符串时qcloud_cos会跳过endpoint拼接导致生成https:///path的非法URL，需要传None
                Domain=self._settings.cos_domain or None,
                Token =None,
            )
            self._client = CosS3Client(config)
            logger.warning("COS腾讯云对象已经初始化无需重复操作")
        except Exception as e:
            logger.error(f"Cos腾讯云对象存储初始化失败:{str(e)}")

    async def shutdown(self):
        if self._client:
            self._client = None
            logger.info("Cos成功关闭")

    @property
    def client(self)->CosS3Client:
        if self._client is None:
            raise RuntimeError("Cos没有完成初始化，请先完成初始化")
        return self._client

@lru_cache
def get_cos()->Cos:
    return Cos()
