import logging

import sys
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from app.interface.endpoints.routes import router
from app.interface.errors.exception_handler import register_exception_handlers
from fastapi import FastAPI

from app.core.config import get_settings

def setup_logging()->None:
    settings = get_settings()

    # 获取根日志处理器
    root_logger = logging.getLogger()

    # 设置日志处理器等级
    log_level = getattr(logging,settings.log_level)
    root_logger.setLevel(log_level)

    # 日志输出格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt="%Y-%m-%d %H:%M%S"
    )

    # 创建控制台日志输出处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)

    # 将控制台日志处理器添加到根日志处理器中
    root_logger.addHandler(console_handler)

    root_logger.info("log设置成功")

@asynccontextmanager
async def lifespan(app:FastAPI):
    logger.info("沙箱正在初始化")
    try:
        yield
    finally:

        logger.info("沙箱关闭成功")

setup_logging()
logger = logging.getLogger(__name__)

openai_tags = [
    {
        "name":"文件模块",
        "description":"包含**文件增删改查**等API接口，用于实现对沙箱文件的操作"
    },
    {
        "name":"Shell模块",
        "description":"包含**执行/查看Shell**等API接口，用于实现操作沙箱内部的Shell"
    },
    {
        "name":"Supervisor模块",
        "description":"使用接口+Supervisor实现沙箱系统的程序逻辑"
    }
]

app = FastAPI(
    title="沙箱系统",
    description="该沙箱系统预装了Chromo、python、Node.js等支持Shell命令，文件管理"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

register_exception_handlers(app)

app.include_router(router,prefix="/api")