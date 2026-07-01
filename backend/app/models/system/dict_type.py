"""sys_dict_type 字典类型表(若依风格)

字典的「分类」,例如 sys_user_sex(用户性别)、sys_normal_disable(系统开关)
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysDictType(BaseModel):
    """字典类型"""

    __tablename__ = "sys_dict_type"
    __table_args__ = {"comment": "字典类型表"}

    dict_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="字典主键")
    dict_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="字典名称")
    dict_type: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True, comment="字典类型")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="状态(0正常 1停用)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysDictType"]