"""system 子包 API 集合"""
from app.api.v1.system.dept import router as dept_router
from app.api.v1.system.menu import router as menu_router
from app.api.v1.system.post import router as post_router
from app.api.v1.system.role import router as role_router
from app.api.v1.system.user import router as user_router

__all__ = ["user_router", "role_router", "menu_router", "dept_router", "post_router"]
