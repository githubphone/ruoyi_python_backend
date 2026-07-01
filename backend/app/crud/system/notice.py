"""通知公告 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.notice import SysNotice
from app.schemas.system.notice import NoticeCreate, NoticeQuery, NoticeUpdate


class CRUDNotice(CRUDBase[SysNotice, NoticeCreate, NoticeUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        q: NoticeQuery,
    ) -> tuple[int, Sequence[SysNotice]]:
        filters = []
        if q.notice_title:
            filters.append(SysNotice.notice_title.like(f"%{q.notice_title}%"))
        if q.notice_type:
            filters.append(SysNotice.notice_type == q.notice_type)
        if q.status:
            filters.append(SysNotice.status == q.status)
        return await super().list_paged(
            db,
            q.page_num,
            q.page_size,
            filters=filters,
            order_by=[SysNotice.notice_id.desc()],
        )

    async def list_top(self, db: AsyncSession, limit: int = 10) -> Sequence[SysNotice]:
        """首页 widget 调用:返回最新 N 条 status=0 的公告"""
        stmt = (
            select(SysNotice)
            .where(SysNotice.status == "0")
            .order_by(SysNotice.notice_id.desc())
            .limit(limit)
        )
        return (await db.execute(stmt)).scalars().all()


notice_crud = CRUDNotice(SysNotice)

__all__ = ["CRUDNotice", "notice_crud"]