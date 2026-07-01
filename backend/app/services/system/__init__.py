"""system 子包 service 集合"""
from app.services.system.dept import DeptService, dept_service
from app.services.system.menu import MenuService, menu_service
from app.services.system.post import PostService, post_service
from app.services.system.role import RoleService, role_service
from app.services.system.user import UserService, user_service

__all__ = [
    "UserService",
    "user_service",
    "RoleService",
    "role_service",
    "MenuService",
    "menu_service",
    "DeptService",
    "dept_service",
    "PostService",
    "post_service",
]
