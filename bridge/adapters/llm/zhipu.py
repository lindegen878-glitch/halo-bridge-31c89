"""智谱 AI (ChatGLM) 适配器"""

import time

import httpx

from .base import BaseLLMAdapter, LLMRequest, LLMResponse


class ZhipuAdapter(BaseLLMAdapter):
    """智谱 AI (GLM) 适配器

    智谱 API 使用 JWT 鉴权，但也支持简化的 api_key 方式。
    文档: https://open.bigmodel.cn/dev/api
    """

    name = "zhipu"

    def __init__(self, api_key: str, endpoint: str = "https://open.bigmodel.cn/api/paas/v4",
                 model: str = "glm-4-flash", system_prompt: str = "",
                 max_tokens: int = 512, temperature: float = 0.7):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.system_prompt = system_prompt
        self._max_tokens = max_tokens
        self._temperature = temperature

    async def chat(self, request: LLMRequest) -> LLMResponse:
        messages = list(request.messages)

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
            provider="zhipu",
            usage=data.get("usage", {}),
        )

    async def health_check(self) -> bool:
        try:
            await self.chat(LLMRequest(messages=[{"role": "user", "content": "ping"}]))
            return True
        except Exception:
            return False
