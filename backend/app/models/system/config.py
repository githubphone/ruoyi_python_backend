"""sys_config 参数配置表(若依风格)

键值对形式的全局参数,例如:
- sys.user.initPassword = "123456"
- sys.account.captchaEnabled = "true"

带 Redis 缓存(读多写少)
"""
from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SysConfig(BaseModel):
    """参数配置"""

    __tablename__ = "sys_config"
    __table_args__ = {"comment": "参数配置表"}

    config_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="参数主键")
    config_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="参数名称")
    config_key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True, comment="参数键名")
    config_value: Mapped[str | None] = mapped_column(String(500), default="", comment="参数键值")
    config_type: Mapped[str] = mapped_column(String(1), default="N", server_default="N", comment="系统内置(Y是 N否)")
    remark: Mapped[str | None] = mapped_column(String(500), default="", comment="备注")


__all__ = ["SysConfig"]