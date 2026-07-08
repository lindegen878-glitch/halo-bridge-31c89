"""阿里云机器翻译适配器"""

import hashlib
import hmac
import time
import uuid
from urllib.parse import quote

import httpx

from .base import BaseTranslationAdapter, TranslationRequest, TranslationResponse


class AliCloudTranslationAdapter(BaseTranslationAdapter):
    """阿里云机器翻译适配器

    文档: https://help.aliyun.com/document_detail/158272.html
    """

    name = "alicloud"

    def __init__(self, access_key_id: str, access_key_secret: str,
                 endpoint: str = "https://mt.cn-hangzhou.aliyuncs.com"):
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.endpoint = endpoint

    def _sign(self, params: dict) -> str:
        """阿里云 POP 签名 (HMAC-SHA1)"""
        # 按 key 排序
        sorted_params = sorted(params.items(), key=lambda x: x[0])
        # 构造规范化查询字符串
        canonicalized = "&".join(
            f"{self._percent_encode(k)}={self._percent_encode(str(v))}"
            for k, v in sorted_params
        )
        string_to_sign = f"POST&{self._percent_encode('/')}&{self._percent_encode(canonicalized)}"
        key = self.access_key_secret + "&"
        signature = hmac.new(key.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha1).digest()
        return quote(signature.hex().upper())

    @staticmethod
    def _percent_encode(s: str) -> str:
        """百分号编码，特殊处理 ~ - _ . +"""
        s = quote(s, safe="")
        # 阿里特殊编码：将 %20 替换为 %2520 等
        return s.replace("+", "%20").replace("*", "%2A").replace("%7E", "~")

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        nonce = str(uuid.uuid4())

        params = {
            "Action": "TranslateGeneral",
            "Version": "2018-10-12",
            "FormatType": "text",
            "SourceLanguage": request.source_lang,
            "TargetLanguage": request.target_lang,
            "SourceText": request.text,
            "AccessKeyId": self.access_key_id,
            "SignatureMethod": "HMAC-SHA1",
            "SignatureVersion": "1.0",
            "SignatureNonce": nonce,
            "Timestamp": timestamp,
            "Format": "JSON",
        }
        params["Signature"] = self._sign(params)

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self.endpoint, data=params)
            resp.raise_for_status()
            data = resp.json()

        if "Code" in data and data["Code"] != "200":
            raise RuntimeError(f"阿里云翻译错误 [{data.get('Code')}]: {data.get('Message', '未知错误')}")

        result = data.get("Data", {})
        translated = result.get("Translated", "")
        if isinstance(translated, list):
            translated = translated[0] if translated else ""

        return TranslationResponse(
            original_text=request.text,
            translated_text=translated,
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            provider="alicloud",
        )

    async def health_check(self) -> bool:
        try:
            await self.translate(TranslationRequest(text="hello", source_lang="en", target_lang="zh"))
            return True
        except Exception:
            return False
