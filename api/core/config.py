from typing import Optional

from pydantic_settings import BaseSettings,SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    env:str = "development"
    log_level:str = "INFO"
    app_config_path:str = "config.yaml"

    #数据库相关配置
    sqlalchemy_database_url:str = "postgresql+asyncpg://postgres:postgres@localhost:5432/manus"

    #redis配置
    redis_host:str = "localhost"
    redis_port:int = 6379
    redis_db:int =0
    redis_password:str|None = None

    #cos 配置 腾讯云对象存储
    cos_secret_id:str = ""
    cos_secret_key:str = ""
    cos_regin:str = ""
    cos_scheme:str = ""
    cos_budget:str = ""
    cos_domain:str = ""

    #sandbox 配置
    sandbox_address:Optional[str] = None
    sandbox_host:Optional[str] = None
    sandbox_image:Optional[str] = None
    sandbox_name_prefix:Optional[str] = None
    sandbox_ttl_minutes:Optional[int] = 60
    sandbox_network:Optional[str] =None
    sandbox_chrome_args:Optional[str] = None
    sandbox_https_proxy:Optional[str] = None
    sandbox_http_proxy:Optional[str] = None
    sandbox_no_proxy:Optional[str] = None

    # ignore 代表的是在env中忽略在这个类没有定义的变量
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding = "utf-8",
        extra = "ignore"
    )


# 装饰器 在整个程序的声明周期内只会执行一次
@lru_cache
def get_settings() -> Settings:
    """获取当前项目的配置信息，对内容进行缓存，避免重复读取"""
    settings = Settings()
    return settings