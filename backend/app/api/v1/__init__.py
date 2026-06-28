"""API v1 路由聚合

直接 import 所有 router,不嵌套 include,避免 FastAPI 路由不 flatten 的问题。
"""

from app.api.v1.auth import router as auth_router
from app.api.v1.monitor.operlog import router as operlog_router
from app.api.v1.monitor.loginlog import router as loginlog_router

ALL_ROUTERS = [auth_router, operlog_router, loginlog_router]

__all__ = ["ALL_ROUTERS", "auth_router", "operlog_router", "loginlog_router"]