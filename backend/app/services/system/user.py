"""用户服务层(业务逻辑)"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.core.security import hash_password
from app.crud.system.user import user_crud
from app.models.system.user import SysUser
from app.schemas.system.user import UserCreate, UserUpdate


class UserService:
    async def create(self, db: AsyncSession, payload: UserCreate) -> SysUser:
        if not await user_crud.check_user_name_unique(db, payload.user_name):
            raise BusinessException(f"登录账号 '{payload.user_name}' 已存在")
        # 业务字段
        user_dict = payload.model_dump(exclude={"password", "role_ids", "post_ids"})
        user_dict["password"] = hash_password(payload.password)
        user = await user_crud.create(db, user_dict)
        if payload.role_ids:
            await user_crud.assign_roles(db, user.user_id, payload.role_ids)
        if payload.post_ids:
            await user_crud.assign_posts(db, user.user_id, payload.post_ids)
        return user

    async def update(self, db: AsyncSession, user_id: int, payload: UserUpdate) -> SysUser | None:
        existing = await user_crud.get_by_id(db, user_id)
        if existing is None:
            raise BusinessException("用户不存在")
        if existing.user_id == 1:
            raise BusinessException("不允许修改超级管理员")
        data = payload.model_dump(exclude_unset=True)
        role_ids = data.pop("role_ids", None)
        post_ids = data.pop("post_ids", None)
        if data:
            await user_crud.update(db, user_id, data)
        if role_ids is not None:
            await user_crud.assign_roles(db, user_id, role_ids)
        if post_ids is not None:
            await user_crud.assign_posts(db, user_id, post_ids)
        return await user_crud.get_by_id(db, user_id)

    async def delete(self, db: AsyncSession, user_id: int) -> None:
        existing = await user_crud.get_by_id(db, user_id)
        if existing is None:
            return
        if existing.user_id == 1:
            raise BusinessException("不允许删除超级管理员")
        if existing.user_name == "admin":
            raise BusinessException("不允许删除 admin 账号")
        await user_crud.delete(db, user_id)
        # 清理关联
        from app.models.system.user_post import SysUserPost
        from app.models.system.user_role import SysUserRole

        await db.execute(SysUserRole.__table__.delete().where(SysUserRole.user_id == user_id))
        await db.execute(SysUserPost.__table__.delete().where(SysUserPost.user_id == user_id))
        await db.commit()

    async def reset_password(self, db: AsyncSession, user_id: int, new_password: str) -> None:
        existing = await user_crud.get_by_id(db, user_id)
        if existing is None:
            raise BusinessException("用户不存在")
        existing.password = hash_password(new_password)
        await db.commit()

    async def change_status(self, db: AsyncSession, user_id: int, status: str) -> None:
        existing = await user_crud.get_by_id(db, user_id)
        if existing is None:
            raise BusinessException("用户不存在")
        if existing.user_id == 1:
            raise BusinessException("不允许停用超级管理员")
        existing.status = status
        await db.commit()

    async def assign_roles(self, db: AsyncSession, user_id: int, role_ids: list[int]) -> None:
        existing = await user_crud.get_by_id(db, user_id)
        if existing is None:
            raise BusinessException("用户不存在")
        await user_crud.assign_roles(db, user_id, role_ids)


user_service = UserService()

__all__ = ["UserService", "user_service"]
