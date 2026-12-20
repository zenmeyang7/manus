import asyncio
from typing import Any

import httpx

class AppException(RuntimeError):
    """基础应用异常类，继承RuntimeError"""

    def __init__ (
            self,
            code:int=400,#自定业务错误码
            status_code:int =400,
            msg:str = "应用发生错误请稍后尝试",
            data:Any = None,
    ):
        """构造函数，完成错误数据初始化"""
        self.code =code
        self.status_code = status_code
        self.msg = msg
        self.data = data
        super().__init__(msg)

class BadRequestError(AppException):
    def __init__(self,msg:str="客户端请求错误，请检查后重试"):
        super().__init__(code=400,status_code = 400,msg=msg)

class NotFoundError(AppException):
    def __init__(self,msg:str="资源未找到"):
        super().__init__(code=404,status_code = 404,msg=msg)

class ValidationErro(AppException):
    def __init__(self,msg:str="请求参数数据校验错误"):
        super().__init__(code=422,status_code = 422,msg=msg)

class TooManusRequestError(AppException):
    def __init__(self,msg:str="请求过多，触发限流"):
        super().__init__(code=429,status_code = 429,msg=msg)

class SeverRequestError(AppException):
    def __init__(self,msg:str="服务器异常错误"):
        super().__init__(code=500,status_code = 500,msg=msg)

class RetryableError(RuntimeError):
    """可重试错误：网络连接失败、请求超时、限流、服务端临时故障等"""

class ToolExecutionError(RuntimeError):
    """工具执行错误：参数不合法、工具内部执行失败等，不可重试"""

try:
    # openai 的连接/超时异常没有 httpx 类型和 status_code，需要单独识别
    from openai import APIConnectionError as _OpenAIAPIConnectionError
    _OPENAI_RETRYABLE_TYPES = (_OpenAIAPIConnectionError,)
except ImportError:  # pragma: no cover - openai 是项目依赖，正常不会走到这里
    _OPENAI_RETRYABLE_TYPES = ()

# 这些状态码代表暂时性故障，可以安全地重试
_RETRYABLE_STATUS_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})

def _status_code_of(exc:BaseException)->int | None:
    """从 httpx/openai 等异常中提取 HTTP 状态码"""
    status = getattr(exc,"status_code",None)
    if status is None:
        status = getattr(getattr(exc,"response",None),"status_code",None)
    return status

def is_retryable_error(exc:BaseException)->bool:
    """判断异常是否属于“暂时性错误”，只有这类错误才值得重试。

    不可重试的错误包括：LLM 参数生成不规范、工具内部业务失败、
    鉴权/参数校验等 4xx 错误、未知工具等。
    """
    if isinstance(exc,RetryableError):
        return True
    if isinstance(exc,TooManusRequestError):
        return True
    # 业务异常（含 SeverRequestError）默认不可重试
    if isinstance(exc,AppException):
        return False
    if isinstance(exc,_OPENAI_RETRYABLE_TYPES):
        return True
    if isinstance(exc,(asyncio.TimeoutError,TimeoutError,ConnectionError)):
        return True
    # playwright 的 TimeoutError 不一定继承 asyncio.TimeoutError，按类型名+模块判断
    exc_type = type(exc)
    if exc_type.__module__.startswith("playwright"):
        if exc_type.__name__ == "TimeoutError":
            return True
        # 浏览器连接被拒绝/重置、页面被关闭等网络层错误
        message = str(exc).lower()
        network_keywords = (
            "econnrefused","econnreset","connection","net::err",
            "target closed","browser has been closed","disconnected",
        )
        if any(keyword in message for keyword in network_keywords):
            return True
    # httpx 的 TransportError 覆盖 ConnectError/ReadError/WriteError/
    # PoolTimeout/TimeoutException/RemoteProtocolError 等网络层错误
    if isinstance(exc,httpx.TransportError):
        return True
    if _status_code_of(exc) in _RETRYABLE_STATUS_CODES:
        return True
    return False