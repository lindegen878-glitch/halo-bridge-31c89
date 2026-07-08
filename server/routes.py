"""API 路由定义

模仿 Halliday HALO 的 API 结构，提供以下端点:

- POST /api/halo/translate    翻译
- POST /api/halo/chat         对话
- POST /api/halo/session      会话管理
- GET  /api/halo/health       健康检查
- GET  /api/halo/engines      已启用的引擎列表
"""

import logging
from typing import Optional

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field

from bridge.adapters.translation.base import TranslationRequest
from bridge.adapters.llm.base import LLMRequest


logger = logging.getLogger("halo-bridge")


# --- 请求模型 ---

class TranslateRequest(BaseModel):
    text: str = Field(..., description="待翻译文本", min_length=1)
    source_lang: str = Field(default="auto", description="源语言代码")
    target_lang: str = Field(default="zh", description="目标语言代码")
    adapter: Optional[str] = Field(default=None, description="翻译引擎 (baidu/tencent/alicloud)，不填则使用默认")
    session_id: Optional[str] = Field(default=None, description="会话 ID")

class ChatRequest(BaseModel):
    message: str = Field(..., description="用户消息", min_length=1)
    session_id: Optional[str] = Field(default=None, description="会话 ID，不填则自动创建")
    adapter: Optional[str] = Field(default=None, description="LLM 引擎 (deepseek/zhipu/qwen)，不填则使用默认")
    system_prompt: Optional[str] = Field(default=None, description="覆盖系统提示词")
    max_tokens: int = Field(default=512, ge=1, le=4096)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

class SessionRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    action: str = Field(default="get", description="操作: get / clear / delete")


def build_router(state: dict) -> APIRouter:
    router = APIRouter(prefix="/api/halo", tags=["HALO"])

    config = state["config"]
    translation_registry = state["translation_registry"]
    translation_default = state["translation_default"]
    llm_registry = state["llm_registry"]
    llm_default = state["llm_default"]
    session_manager = state["session_manager"]

    api_key = config.get("server", {}).get("api_key", "")

    def _check_auth(request: Request):
        if api_key:
            auth = request.headers.get("Authorization", "")
            expected = f"Bearer {api_key}"
            if auth != expected:
                raise HTTPException(status_code=401, detail="未授权访问")

    # --- 翻译 ---

    @router.post("/translate")
    async def translate(req: TranslateRequest, request: Request):
        """翻译文本"""
        _check_auth(request)

        adapter_name = req.adapter or translation_default
        adapter = translation_registry.get(adapter_name)
        if not adapter:
            available = ", ".join(translation_registry.names) or "无可用引擎"
            raise HTTPException(status_code=400, detail=f"翻译引擎 '{adapter_name}' 不可用。可用: {available}")

        try:
            result = await adapter.translate(TranslationRequest(
                text=req.text,
                source_lang=req.source_lang,
                target_lang=req.target_lang,
            ))
            return {
                "original": result.original_text,
                "translated": result.translated_text,
                "source_lang": result.source_lang,
                "target_lang": result.target_lang,
                "provider": result.provider,
            }
        except Exception as e:
            logger.error(f"翻译失败: {e}")
            raise HTTPException(status_code=502, detail=f"翻译服务错误: {e}")

    # --- 对话 ---

    @router.post("/chat")
    async def chat(req: ChatRequest, request: Request):
        """AI 对话"""
        _check_auth(request)

        adapter_name = req.adapter or llm_default
        adapter = llm_registry.get(adapter_name)
        if not adapter:
            available = ", ".join(llm_registry.names) or "无可用引擎"
            raise HTTPException(status_code=400, detail=f"LLM 引擎 '{adapter_name}' 不可用。可用: {available}")

        # 会话管理
        sid = req.session_id or "default"
        max_hist = config.get("halo", {}).get("max_history", 20)
        session = session_manager.get_or_create(sid, max_history=max_hist)

        # 如果提供了覆盖的 system_prompt，设置它
        if req.system_prompt and (not session.history or session.history[0].get("role") != "system"):
            session.history.insert(0, {"role": "system", "content": req.system_prompt})

        session.add_message("user", req.message)
        messages = session.get_messages()

        try:
            result = await adapter.chat(LLMRequest(
                messages=messages,
                max_tokens=req.max_tokens,
                temperature=req.temperature,
            ))
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            raise HTTPException(status_code=502, detail=f"LLM 服务错误: {e}")

        session.add_message("assistant", result.content)

        return {
            "reply": result.content,
            "session_id": sid,
            "model": result.model,
            "provider": result.provider,
            "usage": result.usage,
        }

    # --- 会话管理 ---

    @router.post("/session")
    async def manage_session(req: SessionRequest, request: Request):
        """管理会话"""
        _check_auth(request)

        if req.action == "get":
            max_hist = config.get("halo", {}).get("max_history", 20)
            session = session_manager.get_or_create(req.session_id, max_history=max_hist)
            return {
                "session_id": req.session_id,
                "message_count": len(session.history),
                "history": session.get_messages(),
            }
        elif req.action == "clear":
            max_hist = config.get("halo", {}).get("max_history", 20)
            session = session_manager.get_or_create(req.session_id, max_history=max_hist)
            session.clear()
            return {"session_id": req.session_id, "status": "cleared"}
        elif req.action == "delete":
            session_manager.delete(req.session_id)
            return {"session_id": req.session_id, "status": "deleted"}
        else:
            raise HTTPException(status_code=400, detail=f"未知操作: {req.action}")

    # --- 健康检查 ---

    @router.get("/health")
    async def health():
        """服务健康检查 + 各引擎状态"""
        trans_status = {}
        for name in translation_registry.names:
            adapter = translation_registry.get(name)
            trans_status[name] = "ok" if adapter and await adapter.health_check() else "error"

        llm_status = {}
        for name in llm_registry.names:
            adapter = llm_registry.get(name)
            if adapter:
                try:
                    ok = await adapter.health_check()
                    llm_status[name] = "ok" if ok else "error"
                except Exception:
                    llm_status[name] = "error"
            else:
                llm_status[name] = "not_configured"

        return {
            "service": "HALO Bridge",
            "version": "1.0.0",
            "status": "running",
            "translation": trans_status,
            "llm": llm_status,
        }

    # --- 引擎列表 ---

    @router.get("/engines")
    async def list_engines():
        """列出已启用的引擎"""
        return {
            "translation": {
                "default": translation_default,
                "available": translation_registry.names,
            },
            "llm": {
                "default": llm_default,
                "available": llm_registry.names,
            },
        }

    return router
