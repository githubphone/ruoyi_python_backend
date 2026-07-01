"""system 子包 crud 集合"""
from app.crud.system.dept import CRUDDept, dept_crud
from app.crud.system.menu import CRUDMenu, menu_crud
from app.crud.system.post import CRUDPost, post_crud
from app.crud.system.role import CRUDRole, role_crud
from app.crud.system.user import CRUDUser, user_crud

__all__ = [
    "CRUDUser",
    "user_crud",
    "CRUDRole",
    "role_crud",
    "CRUDMenu",
    "menu_crud",
    "CRUDDept",
    "dept_crud",
    "CRUDPost",
    "post_crud",
]
