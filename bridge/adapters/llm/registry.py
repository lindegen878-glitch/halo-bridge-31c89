"""LLM 适配器注册中心"""

from typing import Optional

from .base import BaseLLMAdapter
from .deepseek import DeepSeekAdapter
from .zhipu import ZhipuAdapter
from .qwen import QwenAdapter


class LLMRegistry:
    """LLM 适配器注册中心"""

    def __init__(self):
        self._adapters: dict[str, BaseLLMAdapter] = {}

    def register(self, adapter: BaseLLMAdapter):
        self._adapters[adapter.name] = adapter

    def get(self, name: str) -> Optional[BaseLLMAdapter]:
        return self._adapters.get(name)

    @property
    def names(self) -> list[str]:
        return list(self._adapters.keys())


def build_llm_registry(config: dict) -> tuple[LLMRegistry, str]:
    """从配置构建 LLM 注册中心"""
    registry = LLMRegistry()

    deepseek_cfg = config.get("deepseek", {})
    if deepseek_cfg.get("api_key"):
        registry.register(DeepSeekAdapter(
            api_key=deepseek_cfg["api_key"],
            endpoint=deepseek_cfg.get("endpoint", "https://api.deepseek.com/v1"),
            model=deepseek_cfg.get("model", "deepseek-chat"),
            system_prompt=deepseek_cfg.get("system_prompt", ""),
            max_tokens=deepseek_cfg.get("max_tokens", 512),
            temperature=deepseek_cfg.get("temperature", 0.7),
        ))

    zhipu_cfg = config.get("zhipu", {})
    if zhipu_cfg.get("api_key"):
        registry.register(ZhipuAdapter(
            api_key=zhipu_cfg["api_key"],
            endpoint=zhipu_cfg.get("endpoint", "https://open.bigmodel.cn/api/paas/v4"),
            model=zhipu_cfg.get("model", "glm-4-flash"),
            system_prompt=zhipu_cfg.get("system_prompt", ""),
            max_tokens=zhipu_cfg.get("max_tokens", 512),
            temperature=zhipu_cfg.get("temperature", 0.7),
        ))

    qwen_cfg = config.get("qwen", {})
    if qwen_cfg.get("api_key"):
        registry.register(QwenAdapter(
            api_key=qwen_cfg["api_key"],
            endpoint=qwen_cfg.get("endpoint", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=qwen_cfg.get("model", "qwen-turbo"),
            system_prompt=qwen_cfg.get("system_prompt", ""),
            max_tokens=qwen_cfg.get("max_tokens", 512),
            temperature=qwen_cfg.get("temperature", 0.7),
        ))

    default = config.get("default_adapter", "deepseek")
    return registry, default
