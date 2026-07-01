"""sys_dept 部门表(若依风格)

self-ref parent_id + ancestors 路径字符串,用于 5 种数据权限范围过滤。
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel, SoftDeleteMixin


class SysDept(BaseModel, SoftDeleteMixin):
    """部门表"""

    __tablename__ = "sys_dept"
    __table_args__ = {"comment": "部门表"}

    dept_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="部门ID")
    parent_id: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default="0", comment="父部门ID(0为顶级)"
    )
    ancestors: Mapped[str] = mapped_column(
        String(500), default="", comment="祖级列表(逗号分隔,如 '0,100,101')"
    )
    dept_name: Mapped[str] = mapped_column(String(30), nullable=False, comment="部门名称")
    order_num: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0", comment="显示顺序")
    leader: Mapped[str | None] = mapped_column(String(20), default="", comment="负责人")
    phone: Mapped[str | None] = mapped_column(String(11), default="", comment="联系电话")
    email: Mapped[str | None] = mapped_column(String(50), default="", comment="邮箱")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="部门状态(0正常 1停用)")


__all__ = ["SysDept"]
