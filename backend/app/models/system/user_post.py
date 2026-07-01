"""sys_user_post 用户-岗位关联表(若依风格)"""
from __future__ import annotations

from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SysUserPost(Base):
    """用户与岗位关联表(多对多)"""

    __tablename__ = "sys_user_post"
    __table_args__ = {"comment": "用户与岗位关联表"}

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="用户ID")
    post_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="岗位ID")


__all__ = ["SysUserPost"]
