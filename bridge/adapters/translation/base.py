"""翻译适配器基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TranslationRequest:
    """翻译请求"""
    text: str
    source_lang: str = "auto"
    target_lang: str = "zh"

@dataclass
class TranslationResponse:
    """翻译响应"""
    original_text: str
    translated_text: str
    source_lang: str = "auto"
    target_lang: str = "zh"
    provider: str = ""
    extra: dict = field(default_factory=dict)


class BaseTranslationAdapter(ABC):
    """翻译适配器基类"""

    name: str = "base"

    @abstractmethod
    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        """执行翻译"""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        ...
