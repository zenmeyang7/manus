from typing import Protocol,Dict,Any

class LLM(Protocol):
    async def invoke(
            self,
            messages:list[Dict[str,Any]],
            tool_list:list[Dict[str,Any]] = None,
            response_format:Dict[str,Any] = None,
            tool_choice:str = None
                     )->Dict[str,Any]:
        """传递消息列表，工具列表，响应格式，工具选择策略调用llm接口"""
        ...

    @property
    def get_max_tokens(self):
        ...

    @property
    def get_model_name(self):
        ...

    @property
    def get_temperature(self):
        ...
    