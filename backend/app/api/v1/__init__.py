"""API v1 路由聚合

直接 import 所有 router,不嵌套 include,避免 FastAPI 路由不 flatten 的问题。
"""
from app.api.v1.auth import router as auth_router
from app.api.v1.monitor.operlog import router as operlog_router
from app.api.v1.monitor.loginlog import router as loginlog_router
from app.api.v1.monitor.online import router as online_router
from app.api.v1.system.config import router as config_router
from app.api.v1.system.dept import router as dept_router
from app.api.v1.system.dict import data_router as dict_data_router
from app.api.v1.system.dict import type_router as dict_type_router
from app.api.v1.system.menu import router as menu_router
from app.api.v1.system.notice import router as notice_router
from app.api.v1.system.post import router as post_router
from app.api.v1.system.role import router as role_router
from app.api.v1.system.user import router as user_router

ALL_ROUTERS = [
    auth_router,
    operlog_router,
    loginlog_router,
    online_router,
    user_router,
    role_router,
    menu_router,
    dept_router,
    post_router,
    dict_type_router,
    dict_data_router,
    config_router,
    notice_router,
]

__all__ = [
    "ALL_ROUTERS",
    "auth_router",
    "operlog_router",
    "loginlog_router",
    "online_router",
    "user_router",
    "role_router",
    "menu_router",
    "dept_router",
    "post_router",
    "dict_type_router",
    "dict_data_router",
    "config_router",
    "notice_router",
]
