from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from app.interface.schemas import Response
from app.application.errors.exceptions import AppException
from starlette.exceptions import HTTPException

import logging
logger = logging.getLogger(__name__)

def register_exception_handlers(app:FastAPI)->None:
    """处理项目中的所有异常并进行统一处理，涵盖：自定义业务状态异常，Http异常、通用异常"""
    @app.exception_handler(Exception)
    async def exception_handler(req:Request,e:Exception) -> JSONResponse:
        """处理抛出的未定的任意异常，将状态码统一设置为500"""

        logger.error(f"Exception:{str(e)}")
        return JSONResponse(
            status_code=500,
            content = Response(
                code=500,
                msg = "服务器出现异常",
                data = {}
            ).model_dump()
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(req:Response,e:HTTPException) ->JSONResponse:
        """处理所有的http异常，所有状态统一响应结构"""
        logger.error(f"HTTPException:{str(e)}")
        return JSONResponse(
            status_code=e.status_code,
            content = Response(
                code = e.status_code,
                msg = e.detail,
                data = {}
            ).model_dump()
        )

    @app.exception_handler(AppException)
    async def app_exception_handler(req:Response,e:AppException) ->JSONResponse:
            """处理所有的http异常，所有状态统一响应结构"""
            logger.error(f"HTTPException:{str(e.msg)}")
            return JSONResponse(
                status_code=e.status_code,
                content = Response(
                    code = e.status_code,
                    msg = e.msg,
                    data = {}
                ).model_dump()
            )