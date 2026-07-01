"""菜单 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.menu import SysMenu
from app.schemas.system.menu import MenuCreate, MenuUpdate


class CRUDMenu(CRUDBase[SysMenu, MenuCreate, MenuUpdate]):
    async def list_all(
        self,
        db: AsyncSession,
        menu_name: str | None = None,
        status: str | None = None,
    ) -> Sequence[SysMenu]:
        stmt = select(SysMenu)
        if menu_name:
            stmt = stmt.where(SysMenu.menu_name.like(f"%{menu_name}%"))
        if status:
            stmt = stmt.where(SysMenu.status == status)
        stmt = stmt.order_by(SysMenu.parent_id.asc(), SysMenu.order_num.asc())
        return (await db.execute(stmt)).scalars().all()

    async def list_by_role(self, db: AsyncSession, role_ids: list[int]) -> list[SysMenu]:
        """查询角色拥有的菜单"""
        from app.models.system.role_menu import SysRoleMenu

        if not role_ids:
            return []
        stmt = (
            select(SysMenu)
            .join(SysRoleMenu, SysRoleMenu.menu_id == SysMenu.menu_id)
            .where(SysRoleMenu.role_id.in_(role_ids), SysMenu.status == "0")
            .order_by(SysMenu.parent_id.asc(), SysMenu.order_num.asc())
        )
        return list((await db.execute(stmt)).scalars().unique().all())

    async def get_by_ids(self, db: AsyncSession, menu_ids: list[int]) -> list[SysMenu]:
        if not menu_ids:
            return []
        stmt = select(SysMenu).where(SysMenu.menu_id.in_(menu_ids))
        return list((await db.execute(stmt)).scalars().all())

    async def has_child(self, db: AsyncSession, menu_id: int) -> bool:
        stmt = select(func.count()).select_from(SysMenu).where(SysMenu.parent_id == menu_id)
        return ((await db.execute(stmt)).scalar() or 0) > 0

    async def check_name_unique(self, db: AsyncSession, menu_name: str, parent_id: int, exclude_id: int | None = None) -> bool:
        stmt = select(SysMenu.menu_id).where(SysMenu.menu_name == menu_name, SysMenu.parent_id == parent_id)
        if exclude_id is not None:
            stmt = stmt.where(SysMenu.menu_id != exclude_id)
        return (await db.execute(stmt)).first() is None


menu_crud = CRUDMenu(SysMenu)

__all__ = ["CRUDMenu", "menu_crud"]
