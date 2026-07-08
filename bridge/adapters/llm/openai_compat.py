"""OpenAI 兼容 LLM 适配器 — DeepSeek / 通义千问 等兼容 OpenAI 接口的模型"""

import httpx

from .base import BaseLLMAdapter, LLMRequest, LLMResponse


class OpenAICompatibleAdapter(BaseLLMAdapter):
    """OpenAI 接口兼容适配器

    适用于 DeepSeek、通义千问 (DashScope)、以及其他兼容 /v1/chat/completions 的 API。
    """

    name = "openai_compat"

    def __init__(self, endpoint: str, api_key: str, model: str,
                 system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7,
                 name: str = "openai_compat"):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.system_prompt = system_prompt
        self.name = name
        self._max_tokens = max_tokens
        self._temperature = temperature

    async def chat(self, request: LLMRequest) -> LLMResponse:
        messages = list(request.messages)

        # 如果 messages 里没有 system 且配置了 system_prompt，则插入
        if self.system_prompt and not any(m.get("role") == "system" for m in messages):
            messages.insert(0, {"role": "system", "content": self.system_prompt})

        body = {
            "model": self.model,
            "messages": messages,
            "max_tokens": request.max_tokens or self._max_tokens,
            "temperature": request.temperature if request.temperature is not None else self._temperature,
            "stream": False,
        }

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.endpoint}/chat/completions",
                json=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        return LLMResponse(
            content=choice["message"]["content"],
            model=data.get("model", self.model),
            provider=self.name,
            usage=data.get("usage", {}),
        )

    async def health_check(self) -> bool:
        try:
            await self.chat(LLMRequest(messages=[{"role": "user", "content": "ping"}]))
            return True
        except Exception:
            return False


class DeepSeekAdapter(OpenAICompatibleAdapter):
    """DeepSeek 适配器"""

    def __init__(self, api_key: str, endpoint: str = "https://api.deepseek.com/v1",
                 model: str = "deepseek-chat", system_prompt: str = "",
                 max_tokens: int = 512, temperature: float = 0.7):
        super().__init__(
            endpoint=endpoint, api_key=api_key, model=model,
            system_prompt=system_prompt, max_tokens=max_tokens,
            temperature=temperature, name="deepseek",
        )


class QwenAdapter(OpenAICompatibleAdapter):
    """通义千问 (DashScope) 适配器"""

    def __init__(self, api_key: str, endpoint: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
                 model: str = "qwen-turbo", system_prompt: str = "",
                 max_tokens: int = 512, temperature: float = 0.7):
        super().__init__(
            endpoint=endpoint, api_key=api_key, model=model,
            system_prompt=system_prompt, max_tokens=max_tokens,
            temperature=temperature, name="qwen",
        )
