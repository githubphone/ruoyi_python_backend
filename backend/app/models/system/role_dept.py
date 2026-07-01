"""sys_role_dept 角色-部门关联表(若依风格)

data_scope=2(自定权限)时,用此表确定角色能看到的部门列表。
"""
from __future__ import annotations

from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SysRoleDept(Base):
    """角色和部门关联表(数据权限=2时使用)"""

    __tablename__ = "sys_role_dept"
    __table_args__ = {"comment": "角色和部门关联表(数据权限自定)"}

    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="角色ID")
    dept_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="部门ID")


__all__ = ["SysRoleDept"]
