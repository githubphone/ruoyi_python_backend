"""中间件:请求日志 / 异常捕获 / 操作日志(留接口)"""

from __future__ import annotations

import time

from fastapi import FastAPI, Request
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware


class RequestLogMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        # 跳过静态资源和健康检查
        if request.url.path.startswith(("/docs", "/redoc", "/openapi.json", "/health")):
            return await call_next(request)

        try:
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info(
                f"{request.method} {request.url.path} "
                f"-> {response.status_code} ({elapsed_ms:.1f}ms) "
                f"client={request.client.host if request.client else '?'}"
            )
            return response
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.exception(f"{request.method} {request.url.path} ERR ({elapsed_ms:.1f}ms): {exc}")
            raise


def register_middlewares(app: FastAPI) -> None:
    app.add_middleware(RequestLogMiddleware)