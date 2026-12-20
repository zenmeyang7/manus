import logging
from typing import Any 
from fastapi import status
logger = logging.getLogger(__name__)

class AppException(Exception):
    def __init__(
            self,
            msg:str = "应用发生错误请稍后尝试",
            status_code:int = status.HTTP_500_INTERNAL_SERVER_ERROR,
            data:Any = None
    )->None:
        self.msg = msg
        self.status_code = status_code
        self.data = data

        super().__init__(self.msg)

class NotFoundException(AppException):
    def __init__(self,msg:str="资源未找到,请稍后尝试"):
        super().__init__(msg=msg,status_code=status.HTTP_404_NOT_FOUND)

class BadRequestException(AppException):
    def __init__(self,msg,str="客户端请求错误，请稍后重试") -> None:
        super().__init__(msg=msg,status_code=status.HTTP_400_BAD_REQUEST)