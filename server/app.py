"""HALO Bridge 主应用"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from bridge.adapters.translation.registry import TranslationRegistry, build_translation_registry
from bridge.adapters.llm.registry import LLMRegistry, build_llm_registry
from bridge.session import SessionManager
from server.routes import build_router


logger = logging.getLogger("halo-bridge")


def create_app(config: dict) -> FastAPI:
    """工厂函数：从配置创建 FastAPI 应用"""

    # 构建适配器
    translation_registry, trans_default = build_translation_registry(config.get("translation", {}))
    llm_registry, llm_default = build_llm_registry(config.get("llm", {}))

    # 会话管理
    session_manager = SessionManager(
        session_ttl=config.get("halo", {}).get("session_ttl", 3600),
    )

    # 应用状态
    state = {
        "config": config,
        "translation_registry": translation_registry,
        "translation_default": trans_default,
        "llm_registry": llm_registry,
        "llm_default": llm_default,
        "session_manager": session_manager,
    }

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info(f"HALO Bridge 启动 — 翻译引擎: {translation_registry.names}, LLM 引擎: {llm_registry.names}")
        yield
        logger.info("HALO Bridge 关闭")

    app = FastAPI(
        title="HALO Bridge",
        description="Halliday 眼镜桥接服务 — 接入国产翻译 / LLM API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state = state  # type: ignore[attr-defined]

    # HTTP 异常处理
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.detail, "code": exc.status_code},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.exception(f"未处理的异常: {exc}")
        return JSONResponse(
            status_code=500,
            content={"error": str(exc), "code": 500},
        )

    # 挂载路由
    router = build_router(state)
    app.include_router(router)

    return app
