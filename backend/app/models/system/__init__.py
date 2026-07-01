"""系统模块模型(集中导出)"""
from app.models.system.config import SysConfig
from app.models.system.dept import SysDept
from app.models.system.dict_data import SysDictData
from app.models.system.dict_type import SysDictType
from app.models.system.login_log import SysLoginLog
from app.models.system.menu import SysMenu
from app.models.system.notice import SysNotice
from app.models.system.oper_log import SysOperLog
from app.models.system.post import SysPost
from app.models.system.role import SysRole
from app.models.system.role_dept import SysRoleDept
from app.models.system.role_menu import SysRoleMenu
from app.models.system.user import SysUser
from app.models.system.user_post import SysUserPost
from app.models.system.user_role import SysUserRole

# 显式 import 所有模型,确保 Base.metadata.create_all 能发现全部表
__all__ = [
    "SysUser",
    "SysRole",
    "SysUserRole",
    "SysRoleDept",
    "SysMenu",
    "SysRoleMenu",
    "SysDept",
    "SysPost",
    "SysUserPost",
    "SysOperLog",
    "SysLoginLog",
    "SysDictType",
    "SysDictData",
    "SysConfig",
    "SysNotice",
]
