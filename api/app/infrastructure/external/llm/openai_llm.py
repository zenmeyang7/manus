from typing import Any, Dict
import logging

from app.domain.externals.llm import LLM
from app.domain.models.app_config import LLMConfig
from app.application.errors.exceptions import RetryableError, SeverRequestError, is_retryable_error

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

class OpenAILLM(LLM):
    def __init__(self,llm_config:LLMConfig,**kwargs):
        self._client = AsyncOpenAI(
            base_url=str(llm_config.base_url),
            # 未配置 key 时允许客户端初始化，真正调用模型时再由服务端返回鉴权错误
            api_key=llm_config.api_key or "EMPTY",
            **kwargs
        )
        self._model_name = llm_config.model_name
        self._temperature = llm_config.temperature
        self._max_tokens = llm_config.max_tokens
        self._time_out = 3600

    @property
    def get_model_name(self):
        return self._model_name

    @property
    def get_temperature(self):
        return self._temperature

    @property
    def get_max_tokens(self):
        return self._max_tokens

    async def invoke(
                self,
                messages:list[Dict[str,Any]],
                tool_list:list[Dict[str,Any]] = None,
                response_format:Dict[str,Any] = None,
                tool_choice:str = None
                         )->Dict[str,Any]:
        # 过滤掉OpenAI接口不认识的消息字段，避免请求体校验失败
        allowed_keys = {"role","content","tool_calls","tool_call_id","name"}
        sanitized_messages = [
            {k:v for k,v in message.items() if k in allowed_keys}
            for message in messages
        ]
        if response_format and not response_format.get("type"):
            response_format = None

        try:
            kwargs:Dict[str,Any] = {
                "model": self._model_name,
                "temperature": self._temperature,
                "max_tokens": self._max_tokens,
                "timeout": self._time_out,
                "messages": sanitized_messages,
            }
            if response_format:
                kwargs["response_format"] = response_format
            if tool_list:
                kwargs["tools"] = tool_list
                kwargs["parallel_tool_calls"] = False
                if tool_choice:
                    kwargs["tool_choice"] = tool_choice

            response = await self._client.chat.completions.create(**kwargs)
            logger.info(f"大模型调用的结果是:{response.model_dump()}")
            return response.choices[0].message.model_dump()
        except Exception as e:
            logger.error(f"调用Openai客户端出现错误:{str(e)}")
            # 连接失败/超时/限流/5xx 交给上层重试；鉴权失败、参数错误等直接失败
            if is_retryable_error(e):
                raise RetryableError(f"调用Openai客户端发起请求错误:{str(e)}") from e
            raise SeverRequestError(f"调用Openai客户端发起请求错误:{str(e)}") from e