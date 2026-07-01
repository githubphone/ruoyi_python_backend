"""菜单管理 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class MenuBase(BaseModel):
    menu_name: str = Field(min_length=1, max_length=50)
    parent_id: int = 0
    order_num: int = 0
    path: Optional[str] = ""
    component: Optional[str] = ""
    query: Optional[str] = ""
    is_frame: str = Field(default="1", description="是否外链(0是 1否)")
    is_cache: str = Field(default="0", description="是否缓存(0缓存 1不缓存)")
    menu_type: str = Field(description="M目录 C菜单 F按钮")
    visible: str = Field(default="0", description="0显示 1隐藏")
    status: str = "0"
    perms: Optional[str] = ""
    icon: Optional[str] = "#"
    remark: Optional[str] = ""


class MenuCreate(MenuBase):
    pass


class MenuUpdate(BaseModel):
    menu_name: Optional[str] = None
    parent_id: Optional[int] = None
    order_num: Optional[int] = None
    path: Optional[str] = None
    component: Optional[str] = None
    query: Optional[str] = None
    is_frame: Optional[str] = None
    is_cache: Optional[str] = None
    menu_type: Optional[str] = None
    visible: Optional[str] = None
    status: Optional[str] = None
    perms: Optional[str] = None
    icon: Optional[str] = None
    remark: Optional[str] = None


class MenuOut(MenuBase):
    menu_id: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MenuTreeNode(MenuOut):
    """菜单树节点(给前端动态路由 + 下拉树)"""

    children: list["MenuTreeNode"] = Field(default_factory=list)


MenuTreeNode.model_rebuild()


class MenuQuery(BaseModel):
    menu_name: Optional[str] = None
    status: Optional[str] = None


class MenuTreeSelect(BaseModel):
    """树形下拉(只返回 id + label + children)"""

    id: int
    label: str
    children: list["MenuTreeSelect"] = Field(default_factory=list)


MenuTreeSelect.model_rebuild()


__all__ = [
    "MenuBase",
    "MenuCreate",
    "MenuUpdate",
    "MenuOut",
    "MenuTreeNode",
    "MenuQuery",
    "MenuTreeSelect",
]
