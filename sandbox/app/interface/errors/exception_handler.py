import logging
from fastapi import status
from fastapi.responses import JSONResponse
logger = logging.getLogger(__name__)

from fastapi import FastAPI, HTTPException, Request
from app.interface.errors.exceptions import AppException
from app.interface.schema.base import Response

def register_exception_handlers(app:FastAPI) -> None:

    @app.exception_handler(AppException)
    async def app_exception_handler(req:Request,e:AppException)->JSONResponse:
        logger.error(f"AppException:{str(e)}")
        return JSONResponse(
            content=Response(code=e.status_code,msg=e.msg,data={}).model_dump(),
            status_code=e.status_code
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(req:Request,e:HTTPException)->JSONResponse:
        logger.error(f"HttpException:{e.detail}")
        return JSONResponse(
            status_code=e.status_code,
            content= Response(
                code = e.status_code,
                msg=e.detail,
                data={}
            ).model_dump()
        )

    @app.exception_handler(Exception)
    async def exception_handler(req:Request,e:Exception)->JSONResponse:
        logger.error(f"HttpException:{str(e)}")
        return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content= Response(
                        code = status.HTTP_500_INTERNAL_SERVER_ERROR,
                        msg=str(e),
                        data={}
                    ).model_dump()
                )

    