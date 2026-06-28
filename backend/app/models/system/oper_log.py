"""sys_oper_log 操作日志表(若依风格)"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

if TYPE_CHECKING:
    pass


class SysOperLog(Base):
    """操作日志表

    记录用户的业务操作(增删改查),通过 @Log 装饰器或中间件自动写入。
    """

    __tablename__ = "sys_oper_log"
    __table_args__ = {"comment": "操作日志记录"}

    oper_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="日志主键")
    title: Mapped[str | None] = mapped_column(String(50), default="", comment="模块标题")
    business_type: Mapped[str | None] = mapped_column(String(2), default="0", comment="业务类型(0其它 1新增 2修改 3删除 4授权 5导出 6导入 7强退 8生成代码 9清空数据)")
    method: Mapped[str | None] = mapped_column(String(100), default="", comment="方法名称")
    request_method: Mapped[str | None] = mapped_column(String(10), default="", comment="请求方式(GET/POST/PUT/DELETE)")
    operator_type: Mapped[str | None] = mapped_column(String(1), default="0", comment="操作类别(0其它 1后台用户 2手机端用户)")
    oper_name: Mapped[str | None] = mapped_column(String(50), default="", comment="操作人员")
    dept_name: Mapped[str | None] = mapped_column(String(50), default="", comment="部门名称")
    oper_url: Mapped[str | None] = mapped_column(String(255), default="", comment="请求URL")
    oper_ip: Mapped[str | None] = mapped_column(String(128), default="", comment="主机地址")
    oper_location: Mapped[str | None] = mapped_column(String(255), default="", comment="操作地点")
    oper_param: Mapped[str | None] = mapped_column(Text, default="", comment="请求参数")
    json_result: Mapped[str | None] = mapped_column(Text, default="", comment="返回参数")
    status: Mapped[str | None] = mapped_column(String(1), default="0", comment="操作状态(0正常 1异常)")
    error_msg: Mapped[str | None] = mapped_column(Text, default="", comment="错误消息")
    oper_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="操作时间")
    cost_time: Mapped[int | None] = mapped_column(BigInteger, default=0, comment="消耗时间(ms)")