"""岗位 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.post import SysPost
from app.schemas.system.post import PostCreate, PostUpdate


class CRUDPost(CRUDBase[SysPost, PostCreate, PostUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        filters: list | None = None,
    ) -> tuple[int, Sequence[SysPost]]:
        return await super().list_paged(
            db, page_num, page_size, filters=filters, order_by=[SysPost.post_sort.asc(), SysPost.post_id.asc()]
        )

    async def list_all(self, db: AsyncSession) -> Sequence[SysPost]:
        stmt = select(SysPost).order_by(SysPost.post_sort.asc())
        return (await db.execute(stmt)).scalars().all()

    async def check_code_unique(self, db: AsyncSession, post_code: str, exclude_id: int | None = None) -> bool:
        stmt = select(SysPost.post_id).where(SysPost.post_code == post_code)
        if exclude_id is not None:
            stmt = stmt.where(SysPost.post_id != exclude_id)
        return (await db.execute(stmt)).first() is None


post_crud = CRUDPost(SysPost)

__all__ = ["CRUDPost", "post_crud"]
