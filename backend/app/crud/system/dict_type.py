"""字典类型 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.dict_type import SysDictType
from app.schemas.system.dict import DictTypeCreate, DictTypeQuery, DictTypeUpdate


class CRUDDictType(CRUDBase[SysDictType, DictTypeCreate, DictTypeUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        q: DictTypeQuery,
    ) -> tuple[int, Sequence[SysDictType]]:
        filters = []
        if q.dict_name:
            filters.append(SysDictType.dict_name.like(f"%{q.dict_name}%"))
        if q.dict_type:
            filters.append(SysDictType.dict_type.like(f"%{q.dict_type}%"))
        if q.status:
            filters.append(SysDictType.status == q.status)
        return await super().list_paged(
            db, q.page_num, q.page_size, filters=filters, order_by=[SysDictType.dict_id.asc()]
        )

    async def list_all_enabled(self, db: AsyncSession) -> Sequence[SysDictType]:
        stmt = select(SysDictType).where(SysDictType.status == "0").order_by(SysDictType.dict_id.asc())
        return (await db.execute(stmt)).scalars().all()

    async def get_by_type(self, db: AsyncSession, dict_type: str) -> SysDictType | None:
        stmt = select(SysDictType).where(SysDictType.dict_type == dict_type)
        return (await db.execute(stmt)).scalar_one_or_none()

    async def check_type_unique(self, db: AsyncSession, dict_type: str, exclude_id: int | None = None) -> bool:
        stmt = select(SysDictType.dict_id).where(SysDictType.dict_type == dict_type)
        if exclude_id is not None:
            stmt = stmt.where(SysDictType.dict_id != exclude_id)
        return (await db.execute(stmt)).first() is None


dict_type_crud = CRUDDictType(SysDictType)

__all__ = ["CRUDDictType", "dict_type_crud"]