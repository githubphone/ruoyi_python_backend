"""角色 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.role import SysRole
from app.models.system.role_dept import SysRoleDept
from app.models.system.role_menu import SysRoleMenu
from app.schemas.system.role import RoleCreate, RoleUpdate


class CRUDRole(CRUDBase[SysRole, RoleCreate, RoleUpdate]):
    async def list_paged(
        self,
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        filters: list | None = None,
    ) -> tuple[int, Sequence[SysRole]]:
        return await super().list_paged(
            db, page_num, page_size, filters=filters, order_by=[SysRole.role_sort.asc(), SysRole.role_id.asc()]
        )

    async def get_by_key(self, db: AsyncSession, role_key: str, exclude_id: int | None = None) -> SysRole | None:
        stmt = select(SysRole).where(SysRole.role_key == role_key, SysRole.del_flag == "0")
        if exclude_id is not None:
            stmt = stmt.where(SysRole.role_id != exclude_id)
        return (await db.execute(stmt)).scalar_one_or_none()

    async def get_menus(self, db: AsyncSession, role_id: int) -> list[int]:
        rows = (await db.execute(select(SysRoleMenu.menu_id).where(SysRoleMenu.role_id == role_id))).all()
        return [r[0] for r in rows]

    async def get_depts(self, db: AsyncSession, role_id: int) -> list[int]:
        rows = (await db.execute(select(SysRoleDept.dept_id).where(SysRoleDept.role_id == role_id))).all()
        return [r[0] for r in rows]

    async def set_menus(self, db: AsyncSession, role_id: int, menu_ids: list[int]) -> None:
        await db.execute(delete(SysRoleMenu).where(SysRoleMenu.role_id == role_id))
        for mid in menu_ids:
            db.add(SysRoleMenu(role_id=role_id, menu_id=mid))
        await db.commit()

    async def set_depts(self, db: AsyncSession, role_id: int, dept_ids: list[int]) -> None:
        await db.execute(delete(SysRoleDept).where(SysRoleDept.role_id == role_id))
        for did in dept_ids:
            db.add(SysRoleDept(role_id=role_id, dept_id=did))
        await db.commit()


role_crud = CRUDRole(SysRole)

__all__ = ["CRUDRole", "role_crud"]
