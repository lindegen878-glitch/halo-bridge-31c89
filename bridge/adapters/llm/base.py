"""LLM 适配器基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LLMRequest:
    """LLM 请求"""
    messages: list[dict]  # [{"role": "user"/"assistant"/"system", "content": "..."}]
    max_tokens: int = 512
    temperature: float = 0.7
    stream: bool = False

@dataclass
class LLMResponse:
    """LLM 响应"""
    content: str
    model: str = ""
    provider: str = ""
    usage: dict = field(default_factory=dict)


class BaseLLMAdapter(ABC):
    """LLM 适配器基类。全部使用 OpenAI 兼容接口风格。"""

    name: str = "base"
    endpoint: str = ""
    model: str = ""
    system_prompt: str = ""

    @abstractmethod
    async def chat(self, request: LLMRequest) -> LLMResponse:
        """执行对话"""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        ...
