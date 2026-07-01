"""sys_role_menu 角色-菜单关联表(若依风格)"""
from __future__ import annotations

from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SysRoleMenu(Base):
    """角色和菜单关联表(多对多)"""

    __tablename__ = "sys_role_menu"
    __table_args__ = {"comment": "角色和菜单关联表"}

    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="角色ID")
    menu_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="菜单ID")


__all__ = ["SysRoleMenu"]
