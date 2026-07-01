"""通知公告 Service 层"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.crud.system.notice import notice_crud
from app.models.system.notice import SysNotice
from app.schemas.system.notice import NoticeCreate, NoticeQuery, NoticeUpdate


class NoticeService:
    async def list_paged(self, db: AsyncSession, q: NoticeQuery) -> tuple[int, Sequence[SysNotice]]:
        return await notice_crud.list_paged(db, q)

    async def list_top(self, db: AsyncSession, limit: int = 10) -> Sequence[SysNotice]:
        return await notice_crud.list_top(db, limit=limit)

    async def get(self, db: AsyncSession, notice_id: int) -> SysNotice:
        n = await notice_crud.get_by_id(db, notice_id)
        if n is None:
            raise BusinessException("通知公告不存在")
        return n

    async def create(
        self,
        db: AsyncSession,
        payload: NoticeCreate,
        current_user_name: str | None = None,
    ) -> SysNotice:
        obj = await notice_crud.create(db, payload)
        if current_user_name:
            obj.create_by = current_user_name
            await db.commit()
            await db.refresh(obj)
        return obj

    async def update(
        self,
        db: AsyncSession,
        notice_id: int,
        payload: NoticeUpdate,
        current_user_name: str | None = None,
    ) -> SysNotice:
        existing = await notice_crud.get_by_id(db, notice_id)
        if existing is None:
            raise BusinessException("通知公告不存在")
        data = payload.model_dump(exclude_unset=True)
        if current_user_name:
            data["update_by"] = current_user_name
        if data:
            await notice_crud.update(db, notice_id, data)
        return await notice_crud.get_by_id(db, notice_id)

    async def delete(self, db: AsyncSession, notice_ids: str) -> int:
        ids = [int(x) for x in notice_ids.split(",") if x.strip()]
        deleted = 0
        for nid in ids:
            await notice_crud.delete(db, nid)
            deleted += 1
        return deleted


notice_service = NoticeService()

__all__ = ["NoticeService", "notice_service"]