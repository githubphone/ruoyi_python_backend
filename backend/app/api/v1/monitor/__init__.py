"""监控模块 API"""
from app.api.v1.monitor.operlog import router as operlog_router
from app.api.v1.monitor.loginlog import router as loginlog_router
from app.api.v1.monitor.online import router as online_router

__all__ = ["operlog_router", "loginlog_router", "online_router"]
