from core.config import get_settings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.infrastructure.storage.cos import get_cos
from app.infrastructure.storage.postgres import get_postgres
from app.infrastructure.storage.redis import get_redis
from app.infrastructure.logging import setup_logging
from app.interface.endpoints.routes import router
from app.interface.errors.exception_handlers import register_exception_handlers

import logging
from contextlib import asynccontextmanager

#加载项目配置信息
settings = get_settings()

# 初始化日志系统
setup_logging()
logger = logging.getLogger()
logger.info("测试")

# 定义FastApi路由tags标签
openapi_tags = [
    {
        "name":"状态模块",
        "description":"包含状态检测等API接口，用于检测系统的运行状态"
    }
]

@asynccontextmanager
async def lifespan(app:FastAPI):
    """创建FastApi应用程序生命周期上下文管理"""
    logger.info("manus正在初始化")

    #初始化redis客户端
    redis = get_redis()
    await redis.init()

    #初始化postgres客户端
    postgres = get_postgres()
    await postgres.init()

    # 初始化腾讯云对象存储
    cos = get_cos()
    await cos.init()

    try:
        yield 
    finally:
        await redis.shundown()
        await postgres.shutdown()
        await cos.shutdown()
        logger.info("manus正在关闭")

app = FastAPI(
    title = "Manus通用智能体",
    description = "Manus是一个通用的AI agent系统，可以完全私用部署，使用A2A+mcp连接Agent/Tool，同时支持在沙箱中运行各种内置工具和操作",
    openapi_tags=openapi_tags,
    version = "1.0.0",
    lifespan=lifespan,
)

# 集中配置CORS中间件 解决跨域问题
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods = ["*"],
    allow_headers=["*"]
)

#注册错误处理器
register_exception_handlers(app)

#集中路由
app.include_router(router,prefix="/api")
