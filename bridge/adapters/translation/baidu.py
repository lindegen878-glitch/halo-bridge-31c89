"""百度翻译适配器"""

import hashlib
import random
import time
from typing import Any

import httpx

from .base import BaseTranslationAdapter, TranslationRequest, TranslationResponse


class BaiduTranslationAdapter(BaseTranslationAdapter):
    """百度翻译 API 适配器

    文档: https://fanyi-api.baidu.com/doc/21
    """

    name = "baidu"

    def __init__(self, appid: str, secret_key: str, endpoint: str = "https://fanyi-api.baidu.com/api/trans/vip/translate"):
        self.appid = appid
        self.secret_key = secret_key
        self.endpoint = endpoint

    def _sign(self, query: str, salt: str) -> str:
        """百度翻译签名: MD5(appid + query + salt + secret_key)"""
        raw = f"{self.appid}{query}{salt}{self.secret_key}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        salt = str(random.randint(32768, 65536))
        sign = self._sign(request.text, salt)

        params: dict[str, Any] = {
            "q": request.text,
            "from": request.source_lang,
            "to": request.target_lang,
            "appid": self.appid,
            "salt": salt,
            "sign": sign,
        }

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self.endpoint, data=params)
            resp.raise_for_status()
            data = resp.json()

        if "error_code" in data and data["error_code"]:
            raise RuntimeError(f"百度翻译错误 [{data['error_code']}]: {data.get('error_msg', '未知错误')}")

        result = data["trans_result"][0]
        return TranslationResponse(
            original_text=request.text,
            translated_text=result["dst"],
            source_lang=result.get("src", request.source_lang),
            target_lang=request.target_lang,
            provider="baidu",
        )

    async def health_check(self) -> bool:
        try:
            await self.translate(TranslationRequest(text="hello", source_lang="en", target_lang="zh"))
            return True
        except Exception:
            return False
