"""sys_menu 菜单表(若依风格)

支持三种类型:
- M: 目录(Directory)
- C: 菜单(Menu)
- F: 按钮(Button)

self-ref parent_id 实现树形结构。
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysMenu(BaseModel):
    """菜单/权限表"""

    __tablename__ = "sys_menu"
    __table_args__ = {"comment": "菜单权限表"}

    menu_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="菜单ID")
    menu_name: Mapped[str] = mapped_column(String(50), nullable=False, comment="菜单名称")
    parent_id: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default="0", comment="父菜单ID(0为顶级)"
    )
    order_num: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0", comment="显示顺序")
    path: Mapped[str | None] = mapped_column(String(200), default="", comment="路由地址")
    component: Mapped[str | None] = mapped_column(String(255), default="", comment="组件路径")
    query: Mapped[str | None] = mapped_column(String(255), default="", comment="路由参数")
    is_frame: Mapped[str] = mapped_column(
        String(1), default="1", server_default="1", comment="是否为外链(0是 1否)"
    )
    is_cache: Mapped[str] = mapped_column(
        String(1), default="0", server_default="0", comment="是否缓存(0缓存 1不缓存)"
    )
    menu_type: Mapped[str] = mapped_column(
        String(1), default="", comment="菜单类型(M目录 C菜单 F按钮)"
    )
    visible: Mapped[str] = mapped_column(
        String(1), default="0", server_default="0", comment="菜单状态(0显示 1隐藏)"
    )
    status: Mapped[str] = mapped_column(
        String(1), default="0", server_default="0", comment="菜单状态(0正常 1停用)"
    )
    perms: Mapped[str | None] = mapped_column(String(100), default="", comment="权限标识")
    icon: Mapped[str | None] = mapped_column(String(100), default="#", comment="菜单图标")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysMenu"]
