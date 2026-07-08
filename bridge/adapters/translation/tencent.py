"""腾讯云机器翻译适配器"""

import hashlib
import hmac
import json
import time
from datetime import datetime, timezone

import httpx

from .base import BaseTranslationAdapter, TranslationRequest, TranslationResponse


class TencentTranslationAdapter(BaseTranslationAdapter):
    """腾讯云机器翻译 (TMT) 适配器

    文档: https://cloud.tencent.com/document/api/551/15619
    签名: TC3-HMAC-SHA256
    """

    name = "tencent"

    def __init__(self, secret_id: str, secret_key: str, region: str = "ap-guangzhou",
                 endpoint: str = "https://tmt.tencentcloudapi.com"):
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region
        self.endpoint = endpoint
        self.service = "tmt"
        self.version = "2018-03-21"

    def _sign_tc3(self, payload: str, timestamp: int, date_str: str) -> str:
        """TC3-HMAC-SHA256 签名"""
        # 步骤 1: 拼接规范请求串
        http_method = "POST"
        canonical_uri = "/"
        canonical_querystring = ""
        ct = "application/json; charset=utf-8"
        canonical_headers = f"content-type:{ct}\nhost:tmt.tencentcloudapi.com\nx-tc-action:texttranslate\n"
        signed_headers = "content-type;host;x-tc-action"
        hashed_payload = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        canonical_request = f"{http_method}\n{canonical_uri}\n{canonical_querystring}\n{canonical_headers}\n{signed_headers}\n{hashed_payload}"

        # 步骤 2: 拼接待签名字符串
        algorithm = "TC3-HMAC-SHA256"
        credential_scope = f"{date_str}/{self.service}/tc3_request"
        hashed_canonical = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical}"

        # 步骤 3: 计算签名
        def _hmac(key: bytes, msg: str) -> bytes:
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        secret_date = _hmac(("TC3" + self.secret_key).encode("utf-8"), date_str)
        secret_service = _hmac(secret_date, self.service)
        secret_signing = _hmac(secret_service, "tc3_request")

        return hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        now = datetime.now(timezone.utc)
        timestamp = int(now.timestamp())
        date_str = now.strftime("%Y-%m-%d")

        # 语言代码映射
        lang_map = {"zh": "zh", "en": "en", "ja": "ja", "ko": "ko", "auto": "auto"}
        source = lang_map.get(request.source_lang, request.source_lang)
        target = lang_map.get(request.target_lang, request.target_lang)

        payload = json.dumps({
            "SourceText": request.text,
            "Source": source,
            "Target": target,
            "ProjectId": 0,
        })

        signature = self._sign_tc3(payload, timestamp, date_str)
        authorization = (
            f"TC3-HMAC-SHA256 "
            f"Credential={self.secret_id}/{date_str}/{self.service}/tc3_request, "
            f"SignedHeaders=content-type;host;x-tc-action, "
            f"Signature={signature}"
        )

        headers = {
            "Authorization": authorization,
            "Content-Type": "application/json; charset=utf-8",
            "Host": "tmt.tencentcloudapi.com",
            "X-TC-Action": "TextTranslate",
            "X-TC-Version": self.version,
            "X-TC-Timestamp": str(timestamp),
            "X-TC-Region": self.region,
        }

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self.endpoint, content=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        if "Response" not in data or "Error" in data["Response"]:
            err = data.get("Response", {}).get("Error", {})
            raise RuntimeError(f"腾讯翻译错误 [{err.get('Code', 'unknown')}]: {err.get('Message', '未知错误')}")

        result = data["Response"]
        return TranslationResponse(
            original_text=request.text,
            translated_text=result["TargetText"],
            source_lang=result.get("Source", request.source_lang),
            target_lang=result.get("Target", request.target_lang),
            provider="tencent",
        )

    async def health_check(self) -> bool:
        try:
            await self.translate(TranslationRequest(text="hello", source_lang="en", target_lang="zh"))
            return True
        except Exception:
            return False
