"""用户管理 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    """用户基础字段"""

    user_name: str = Field(min_length=2, max_length=30, description="登录账号")
    nick_name: str = Field(min_length=1, max_length=30, description="用户昵称")
    email: Optional[str] = Field(default="", max_length=50)
    phonenumber: Optional[str] = Field(default="", max_length=11)
    sex: str = Field(default="0", description="性别(0男 1女 2未知)")
    status: str = Field(default="0", description="状态(0正常 1停用)")
    remark: Optional[str] = Field(default="", max_length=500)
    dept_id: Optional[int] = None
    post_ids: list[int] = Field(default_factory=list, description="岗位 ID 列表")
    role_ids: list[int] = Field(default_factory=list, description="角色 ID 列表")


class UserCreate(UserBase):
    """创建用户"""

    password: str = Field(min_length=5, max_length=100, description="初始密码")


class UserUpdate(BaseModel):
    """更新用户(全字段可选)"""

    nick_name: Optional[str] = None
    email: Optional[str] = None
    phonenumber: Optional[str] = None
    sex: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None
    dept_id: Optional[int] = None
    post_ids: Optional[list[int]] = None
    role_ids: Optional[list[int]] = None
    avatar: Optional[str] = None


class UserOut(UserBase):
    """用户完整信息(给编辑/详情页用)"""

    user_id: int
    avatar: Optional[str] = ""
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None
    # 关联字段
    dept_name: Optional[str] = None
    role_names: list[str] = Field(default_factory=list)
    post_names: list[str] = Field(default_factory=list)
    admin: bool = Field(default=False, description="是否超级管理员")

    model_config = {"from_attributes": True}


class UserListItem(BaseModel):
    """用户列表行(扁平)"""

    user_id: int
    user_name: str
    nick_name: str
    email: Optional[str] = ""
    phonenumber: Optional[str] = ""
    sex: Optional[str] = "0"
    avatar: Optional[str] = ""
    status: str
    dept_id: Optional[int] = None
    dept_name: Optional[str] = None
    login_ip: Optional[str] = ""
    login_date: Optional[datetime] = None
    create_time: Optional[datetime] = None
    admin: bool = False

    model_config = {"from_attributes": True}


class UserQuery(BaseModel):
    """用户查询条件"""

    user_name: Optional[str] = None
    phonenumber: Optional[str] = None
    status: Optional[str] = None
    dept_id: Optional[int] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)

    @field_validator("page_num")
    @classmethod
    def _v_page_num(cls, v: int) -> int:
        return max(1, v)


class UserResetPwd(BaseModel):
    """重置密码"""

    user_id: int
    password: str = Field(min_length=5, max_length=100)


class UserChangeStatus(BaseModel):
    """切换状态"""

    user_id: int
    status: str = Field(description="0正常 1停用")


class UserAssignRoles(BaseModel):
    """分配角色"""

    user_id: int
    role_ids: list[int] = Field(default_factory=list)


__all__ = [
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserOut",
    "UserListItem",
    "UserQuery",
    "UserResetPwd",
    "UserChangeStatus",
    "UserAssignRoles",
]
