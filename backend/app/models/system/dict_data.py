"""sys_dict_data 字典数据表(若依风格)

每个 dict_type 下挂一组 dict_data(键值对列表),
例如 sys_user_sex → [男/0, 女/1, 未知/2]
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysDictData(BaseModel):
    """字典数据"""

    __tablename__ = "sys_dict_data"
    __table_args__ = {"comment": "字典数据表"}

    dict_code: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="字典编码")
    dict_sort: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0", comment="字典排序")
    dict_label: Mapped[str] = mapped_column(String(100), nullable=False, comment="字典标签")
    dict_value: Mapped[str] = mapped_column(String(100), nullable=False, comment="字典键值")
    dict_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True, comment="字典类型")
    css_class: Mapped[str | None] = mapped_column(String(100), default="", comment="样式属性(其他)")
    list_class: Mapped[str | None] = mapped_column(String(100), default="default", comment="表格回显样式")
    is_default: Mapped[str] = mapped_column(String(1), default="N", server_default="N", comment="是否默认(Y是 N否)")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="状态(0正常 1停用)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysDictData"]