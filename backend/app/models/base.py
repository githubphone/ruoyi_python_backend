"""ORM 模型基类:含创建时间、更新时间、逻辑删除字段(若依风格)"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.database import Base


class AuditMixin:
    """审计字段(若依风格:create_time / update_time)"""

    create_time: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, server_default=func.now(), comment="创建时间"
    )
    update_time: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间",
    )


class SoftDeleteMixin:
    """逻辑删除(若依 del_flag: '0' 正常, '2' 删除)"""

    del_flag: Mapped[str] = mapped_column(
        String(1), nullable=False, default="0", server_default="0", comment="删除标志(0正常 2删除)"
    )


class BaseModel(Base, AuditMixin):
    """所有表的基础字段"""

    __abstract__ = True

    @declared_attr.directive
    def __tablename__(cls) -> str:  # noqa: N805
        # 默认表名:类名转 snake_case + 's'
        import re

        s = re.sub(r"(?<!^)(?=[A-Z])", "_", cls.__name__).lower()
        return s


__all__ = ["Base", "BaseModel", "AuditMixin", "SoftDeleteMixin"]