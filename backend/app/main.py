"""FastAPI 应用入口"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.api.v1 import ALL_ROUTERS
from app.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.middleware import register_middlewares
from app.database import init_db
from app.redis_client import close_redis, redis_client


@asynccontextmanager
async def lifespan(_: FastAPI):
    """应用生命周期"""
    logger.info(f"[startup] {settings.APP_NAME} v{settings.APP_VERSION}")
    # 初始化数据库(开发模式自动建表)
    await init_db()
    # Redis 健康检查
    try:
        await redis_client.ping()
        logger.info("[startup] Redis OK")
    except Exception as e:
        logger.warning(f"[startup] Redis 连接失败: {e}")
    yield
    logger.info("[shutdown] closing...")
    await close_redis()


def create_app() -> FastAPI:
    """工厂函数"""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.APP_DEBUG,
        lifespan=lifespan,
        docs_url=settings.SWAGGER_PATH if settings.SWAGGER_ENABLED else None,
        redoc_url=settings.REDOC_PATH if settings.SWAGGER_ENABLED else None,
        swagger_ui_parameters={
            "persistAuthorization": True,  # Swagger 记住 token
        },
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 异常处理 + 中间件
    register_exception_handlers(app)
    register_middlewares(app)

    # 路由 — 直接 include 所有 router,前缀 /api/v1
    for router in ALL_ROUTERS:
        app.include_router(router, prefix="/api/v1")

    # 健康检查
    @app.get("/health", tags=["系统"], summary="健康检查")
    async def health():
        return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}

    return app


app = create_app()