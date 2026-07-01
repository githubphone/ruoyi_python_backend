"""角色服务层"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.crud.system.role import role_crud
from app.models.system.role import SysRole
from app.schemas.system.role import RoleCreate, RoleUpdate


class RoleService:
    async def create(self, db: AsyncSession, payload: RoleCreate) -> SysRole:
        if await role_crud.get_by_key(db, payload.role_key):
            raise BusinessException(f"角色权限字符 '{payload.role_key}' 已存在")
        data = payload.model_dump(exclude={"menu_ids", "dept_ids"})
        role = await role_crud.create(db, data)
        await role_crud.set_menus(db, role.role_id, payload.menu_ids or [])
        if payload.data_scope == "2":
            await role_crud.set_depts(db, role.role_id, payload.dept_ids or [])
        return role

    async def update(self, db: AsyncSession, role_id: int, payload: RoleUpdate) -> SysRole | None:
        existing = await role_crud.get_by_id(db, role_id)
        if existing is None:
            raise BusinessException("角色不存在")
        if existing.role_key == "admin" and payload.role_key and payload.role_key != "admin":
            raise BusinessException("不允许修改 admin 角色的权限字符")
        data = payload.model_dump(exclude_unset=True)
        menu_ids = data.pop("menu_ids", None)
        dept_ids = data.pop("dept_ids", None)
        if data:
            await role_crud.update(db, role_id, data)
        if menu_ids is not None:
            await role_crud.set_menus(db, role_id, menu_ids)
        if dept_ids is not None:
            await role_crud.set_depts(db, role_id, dept_ids)
        return await role_crud.get_by_id(db, role_id)

    async def delete(self, db: AsyncSession, role_id: int) -> None:
        existing = await role_crud.get_by_id(db, role_id)
        if existing is None:
            return
        if existing.role_key == "admin":
            raise BusinessException("不允许删除 admin 角色")
        # 检查是否还有用户
        from app.models.system.user_role import SysUserRole

        cnt = (await db.execute(select(SysUserRole).where(SysUserRole.role_id == role_id))).first()
        if cnt is not None:
            raise BusinessException("该角色下还有用户,不能删除")
        await role_crud.delete(db, role_id)


role_service = RoleService()

__all__ = ["RoleService", "role_service"]
