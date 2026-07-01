"""字典数据 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.dict_data import SysDictData
from app.schemas.system.dict import DictDataCreate, DictDataQuery, DictDataUpdate


class CRUDDictData(CRUDBase[SysDictData, DictDataCreate, DictDataUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        q: DictDataQuery,
    ) -> tuple[int, Sequence[SysDictData]]:
        filters = []
        if q.dict_type:
            filters.append(SysDictData.dict_type == q.dict_type)
        if q.dict_label:
            filters.append(SysDictData.dict_label.like(f"%{q.dict_label}%"))
        if q.status:
            filters.append(SysDictData.status == q.status)
        return await super().list_paged(
            db,
            q.page_num,
            q.page_size,
            filters=filters,
            order_by=[SysDictData.dict_sort.asc(), SysDictData.dict_code.asc()],
        )

    async def list_by_type(self, db: AsyncSession, dict_type: str) -> Sequence[SysDictData]:
        """取某类型下所有启用的字典项(供前端 select / DictTag 用)"""
        stmt = (
            select(SysDictData)
            .where(SysDictData.dict_type == dict_type, SysDictData.status == "0")
            .order_by(SysDictData.dict_sort.asc(), SysDictData.dict_code.asc())
        )
        return (await db.execute(stmt)).scalars().all()


dict_data_crud = CRUDDictData(SysDictData)

__all__ = ["CRUDDictData", "dict_data_crud"]