"""角色管理 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RoleBase(BaseModel):
    role_name: str = Field(min_length=1, max_length=30)
    role_key: str = Field(min_length=1, max_length=100, description="权限字符")
    role_sort: int = 0
    data_scope: str = Field(default="1", description="1全部 2自定 3本部门 4本部门及下级 5仅本人")
    status: str = "0"
    remark: Optional[str] = ""


class RoleCreate(RoleBase):
    menu_ids: list[int] = Field(default_factory=list, description="授予的菜单 ID 列表")
    dept_ids: list[int] = Field(default_factory=list, description="自定权限的部门 ID 列表(data_scope=2 时生效)")


class RoleUpdate(BaseModel):
    role_name: Optional[str] = None
    role_key: Optional[str] = None
    role_sort: Optional[int] = None
    data_scope: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None
    menu_ids: Optional[list[int]] = None
    dept_ids: Optional[list[int]] = None


class RoleOut(RoleBase):
    role_id: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None
    admin: bool = False

    model_config = {"from_attributes": True}


class RoleListItem(BaseModel):
    role_id: int
    role_name: str
    role_key: str
    role_sort: int
    data_scope: str
    status: str
    remark: Optional[str] = ""
    create_time: Optional[datetime] = None
    admin: bool = False

    model_config = {"from_attributes": True}


class RoleQuery(BaseModel):
    role_name: Optional[str] = None
    role_key: Optional[str] = None
    status: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


class RoleAssignMenus(BaseModel):
    role_id: int
    menu_ids: list[int] = Field(default_factory=list)


class RoleAssignUsers(BaseModel):
    """批量授权:给一批用户分配这个角色"""

    role_id: int
    user_ids: list[int] = Field(default_factory=list)


__all__ = [
    "RoleBase",
    "RoleCreate",
    "RoleUpdate",
    "RoleOut",
    "RoleListItem",
    "RoleQuery",
    "RoleAssignMenus",
    "RoleAssignUsers",
]
