"""参数配置 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.config import SysConfig
from app.schemas.system.config import ConfigCreate, ConfigQuery, ConfigUpdate


class CRUDConfig(CRUDBase[SysConfig, ConfigCreate, ConfigUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        q: ConfigQuery,
    ) -> tuple[int, Sequence[SysConfig]]:
        filters = []
        if q.config_name:
            filters.append(SysConfig.config_name.like(f"%{q.config_name}%"))
        if q.config_key:
            filters.append(SysConfig.config_key.like(f"%{q.config_key}%"))
        if q.config_type:
            filters.append(SysConfig.config_type == q.config_type)
        return await super().list_paged(
            db, q.page_num, q.page_size, filters=filters, order_by=[SysConfig.config_id.asc()]
        )

    async def get_by_key(self, db: AsyncSession, config_key: str) -> SysConfig | None:
        stmt = select(SysConfig).where(SysConfig.config_key == config_key)
        return (await db.execute(stmt)).scalar_one_or_none()

    async def check_key_unique(self, db: AsyncSession, config_key: str, exclude_id: int | None = None) -> bool:
        stmt = select(SysConfig.config_id).where(SysConfig.config_key == config_key)
        if exclude_id is not None:
            stmt = stmt.where(SysConfig.config_id != exclude_id)
        return (await db.execute(stmt)).first() is None


config_crud = CRUDConfig(SysConfig)

__all__ = ["CRUDConfig", "config_crud"]