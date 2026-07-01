"""system 子包 schema 集合"""
from app.schemas.system.dept import DeptBase, DeptCreate, DeptOut, DeptQuery, DeptTreeNode, DeptUpdate
from app.schemas.system.menu import (
    MenuBase,
    MenuCreate,
    MenuOut,
    MenuQuery,
    MenuTreeNode,
    MenuTreeSelect,
    MenuUpdate,
)
from app.schemas.system.post import PostBase, PostCreate, PostOut, PostQuery, PostUpdate
from app.schemas.system.role import (
    RoleAssignMenus,
    RoleAssignUsers,
    RoleBase,
    RoleCreate,
    RoleListItem,
    RoleOut,
    RoleQuery,
    RoleUpdate,
)
from app.schemas.system.user import (
    UserAssignRoles,
    UserBase,
    UserChangeStatus,
    UserCreate,
    UserListItem,
    UserOut,
    UserQuery,
    UserResetPwd,
    UserUpdate,
)

__all__ = [
    # user
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserOut",
    "UserListItem",
    "UserQuery",
    "UserResetPwd",
    "UserChangeStatus",
    "UserAssignRoles",
    # role
    "RoleBase",
    "RoleCreate",
    "RoleUpdate",
    "RoleOut",
    "RoleListItem",
    "RoleQuery",
    "RoleAssignMenus",
    "RoleAssignUsers",
    # menu
    "MenuBase",
    "MenuCreate",
    "MenuUpdate",
    "MenuOut",
    "MenuTreeNode",
    "MenuQuery",
    "MenuTreeSelect",
    # dept
    "DeptBase",
    "DeptCreate",
    "DeptUpdate",
    "DeptOut",
    "DeptTreeNode",
    "DeptQuery",
    # post
    "PostBase",
    "PostCreate",
    "PostUpdate",
    "PostOut",
    "PostQuery",
]
