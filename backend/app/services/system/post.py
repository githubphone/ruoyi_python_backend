"""岗位服务层"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.crud.system.post import post_crud
from app.models.system.post import SysPost
from app.schemas.system.post import PostCreate, PostUpdate


class PostService:
    async def create(self, db: AsyncSession, payload: PostCreate) -> SysPost:
        if not await post_crud.check_code_unique(db, payload.post_code):
            raise BusinessException(f"岗位编码 '{payload.post_code}' 已存在")
        return await post_crud.create(db, payload)

    async def update(self, db: AsyncSession, post_id: int, payload: PostUpdate) -> SysPost | None:
        existing = await post_crud.get_by_id(db, post_id)
        if existing is None:
            raise BusinessException("岗位不存在")
        data = payload.model_dump(exclude_unset=True)
        if data.get("post_code") and data["post_code"] != existing.post_code:
            if not await post_crud.check_code_unique(db, data["post_code"], exclude_id=post_id):
                raise BusinessException(f"岗位编码 '{data['post_code']}' 已存在")
        if data:
            await post_crud.update(db, post_id, data)
        return await post_crud.get_by_id(db, post_id)

    async def delete(self, db: AsyncSession, post_id: int) -> None:
        await post_crud.delete(db, post_id)


post_service = PostService()

__all__ = ["PostService", "post_service"]
