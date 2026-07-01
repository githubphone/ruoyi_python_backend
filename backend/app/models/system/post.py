"""sys_post 岗位表(若依风格)"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysPost(BaseModel):
    """岗位表"""

    __tablename__ = "sys_post"
    __table_args__ = {"comment": "岗位信息表"}

    post_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="岗位ID")
    post_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="岗位编码")
    post_name: Mapped[str] = mapped_column(String(50), nullable=False, comment="岗位名称")
    post_sort: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0", comment="显示顺序")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="状态(0正常 1停用)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysPost"]
