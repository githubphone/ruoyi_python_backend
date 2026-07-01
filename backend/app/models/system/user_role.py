"""sys_user_role 用户-角色关联表(若依风格)"""
from __future__ import annotations

from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SysUserRole(Base):
    """用户和角色关联表(多对多)"""

    __tablename__ = "sys_user_role"
    __table_args__ = {"comment": "用户和角色关联表"}

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="用户ID")
    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="角色ID")


__all__ = ["SysUserRole"]
