"""sys_role 角色表(若依风格)

字段对齐若依 Java 版 sys_role:
- role_id, role_name, role_key, role_sort
- data_scope: 1全部 2自定 3本部门 4本部门及下级 5仅本人
- status: 0正常 1停用
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel, SoftDeleteMixin


class SysRole(BaseModel, SoftDeleteMixin):
    """角色表"""

    __tablename__ = "sys_role"
    __table_args__ = {"comment": "角色信息表"}

    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="角色ID")
    role_name: Mapped[str] = mapped_column(String(30), nullable=False, comment="角色名称")
    role_key: Mapped[str] = mapped_column(String(100), nullable=False, comment="角色权限字符串")
    role_sort: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0", comment="显示顺序")
    data_scope: Mapped[str] = mapped_column(
        String(1), default="1", server_default="1", comment="数据范围(1全部 2自定 3本部门 4本部门及下级 5仅本人)"
    )
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="角色状态(0正常 1停用)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysRole"]
