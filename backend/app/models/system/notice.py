"""sys_notice 通知公告表(若依风格)

字段:
- notice_id      主键
- notice_title   标题
- notice_type    类型(1通知 2公告)
- notice_content 内容(longtext, 富文本/Markdown 都行)
- status         状态(0正常 1关闭)
- create_by / create_time / update_by / update_time / remark

首页 widget 调 /system/notice/listTop 取最新 N 条
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysNotice(BaseModel):
    """通知公告"""

    __tablename__ = "sys_notice"
    __table_args__ = {"comment": "通知公告表"}

    notice_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="公告ID")
    notice_title: Mapped[str] = mapped_column(String(200), nullable=False, comment="公告标题")
    notice_type: Mapped[str] = mapped_column(String(2), default="1", server_default="1", comment="公告类型(1通知 2公告)")
    notice_content: Mapped[str | None] = mapped_column(Text, default="", comment="公告内容")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="公告状态(0正常 1关闭)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")
    # 内部用 create_by / update_by,BaseModel 给了时间,by 字段我们手写避免依赖 BaseModel 改造
    create_by: Mapped[str | None] = mapped_column(String(64), default="", comment="创建者")
    update_by: Mapped[str | None] = mapped_column(String(64), default="", comment="更新者")


__all__ = ["SysNotice"]