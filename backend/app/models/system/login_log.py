"""sys_login_log 登录日志表(若依风格)"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SysLoginLog(Base):
    """登录日志表

    记录所有登录尝试(成功 / 失败),用于安全审计。
    """

    __tablename__ = "sys_login_log"
    __table_args__ = {"comment": "登录日志记录"}

    info_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="访问主键")
    user_name: Mapped[str | None] = mapped_column(String(50), default="", comment="登录账号")
    ipaddr: Mapped[str | None] = mapped_column(String(128), default="", comment="登录IP地址")
    login_location: Mapped[str | None] = mapped_column(String(255), default="", comment="登录地点")
    browser: Mapped[str | None] = mapped_column(String(50), default="", comment="浏览器类型")
    os: Mapped[str | None] = mapped_column(String(50), default="", comment="操作系统")
    status: Mapped[str | None] = mapped_column(String(1), default="0", comment="登录状态(0成功 1失败)")
    msg: Mapped[str | None] = mapped_column(String(255), default="", comment="提示消息")
    login_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="访问时间")