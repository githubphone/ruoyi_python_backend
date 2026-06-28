"""sys_user 用户表(若依风格)"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel, SoftDeleteMixin

if TYPE_CHECKING:
    pass


class SysUser(BaseModel, SoftDeleteMixin):
    """用户表

    字段含义与若依 Java 版 sys_user 保持一致。
    字段命名遵循 snake_case,Python 属性天然对应数据库列。
    """

    __tablename__ = "sys_user"
    __table_args__ = {"comment": "用户信息表"}

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="用户ID")
    dept_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, default=None, comment="部门ID")
    user_name: Mapped[str] = mapped_column(String(30), nullable=False, comment="登录账号")
    nick_name: Mapped[str] = mapped_column(String(30), nullable=False, comment="用户昵称")
    email: Mapped[str | None] = mapped_column(String(50), default="", comment="邮箱")
    phonenumber: Mapped[str | None] = mapped_column(String(11), default="", comment="手机号")
    sex: Mapped[str | None] = mapped_column(String(1), default="0", comment="性别(0男 1女 2未知)")
    avatar: Mapped[str | None] = mapped_column(String(255), default="", comment="头像地址")
    password: Mapped[str] = mapped_column(String(100), nullable=False, comment="密码(bcrypt)")
    status: Mapped[str] = mapped_column(String(1), default="0", server_default="0", comment="状态(0正常 1停用)")
    login_ip: Mapped[str | None] = mapped_column(String(128), default="", comment="最后登录IP")
    login_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="最后登录时间")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")
    # 若依额外字段
    user_type: Mapped[str] = mapped_column(String(2), default="00", server_default="00", comment="用户类型(00系统用户)")
    # 逻辑字段(不存数据库)
    # admin: 是否超级管理员,登录后判断(若依约定 user_id == 1 为 admin)