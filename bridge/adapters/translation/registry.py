"""翻译适配器注册中心"""

from typing import Optional

from .base import BaseTranslationAdapter
from .baidu import BaiduTranslationAdapter
from .tencent import TencentTranslationAdapter
from .alicloud import AliCloudTranslationAdapter


class TranslationRegistry:
    """翻译适配器注册中心"""

    def __init__(self):
        self._adapters: dict[str, BaseTranslationAdapter] = {}

    def register(self, adapter: BaseTranslationAdapter):
        self._adapters[adapter.name] = adapter

    def get(self, name: str) -> Optional[BaseTranslationAdapter]:
        return self._adapters.get(name)

    @property
    def names(self) -> list[str]:
        return list(self._adapters.keys())


def build_translation_registry(config: dict) -> tuple[TranslationRegistry, str]:
    """从配置构建翻译注册中心"""
    registry = TranslationRegistry()

    baidu_cfg = config.get("baidu", {})
    if baidu_cfg.get("appid") and baidu_cfg.get("secret_key"):
        registry.register(BaiduTranslationAdapter(
            appid=baidu_cfg["appid"],
            secret_key=baidu_cfg["secret_key"],
            endpoint=baidu_cfg.get("endpoint", "https://fanyi-api.baidu.com/api/trans/vip/translate"),
        ))

    tencent_cfg = config.get("tencent", {})
    if tencent_cfg.get("secret_id") and tencent_cfg.get("secret_key"):
        registry.register(TencentTranslationAdapter(
            secret_id=tencent_cfg["secret_id"],
            secret_key=tencent_cfg["secret_key"],
            region=tencent_cfg.get("region", "ap-guangzhou"),
            endpoint=tencent_cfg.get("endpoint", "https://tmt.tencentcloudapi.com"),
        ))

    alicloud_cfg = config.get("alicloud", {})
    if alicloud_cfg.get("access_key_id") and alicloud_cfg.get("access_key_secret"):
        registry.register(AliCloudTranslationAdapter(
            access_key_id=alicloud_cfg["access_key_id"],
            access_key_secret=alicloud_cfg["access_key_secret"],
            endpoint=alicloud_cfg.get("endpoint", "https://mt.cn-hangzhou.aliyuncs.com"),
        ))

    default = config.get("default_adapter", "baidu")
    return registry, default
