"""菜单服务层"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.crud.system.menu import menu_crud
from app.models.system.menu import SysMenu
from app.schemas.system.menu import MenuCreate, MenuUpdate
from app.utils.tree import list_to_tree


class MenuService:
    async def create(self, db: AsyncSession, payload: MenuCreate) -> SysMenu:
        if not await menu_crud.check_name_unique(db, payload.menu_name, payload.parent_id):
            raise BusinessException(f"同级菜单下已存在名称 '{payload.menu_name}'")
        return await menu_crud.create(db, payload)

    async def update(self, db: AsyncSession, menu_id: int, payload: MenuUpdate) -> SysMenu | None:
        existing = await menu_crud.get_by_id(db, menu_id)
        if existing is None:
            raise BusinessException("菜单不存在")
        data = payload.model_dump(exclude_unset=True)
        if data:
            await menu_crud.update(db, menu_id, data)
        return await menu_crud.get_by_id(db, menu_id)

    async def delete(self, db: AsyncSession, menu_id: int) -> None:
        if await menu_crud.has_child(db, menu_id):
            raise BusinessException("存在子菜单,不允许删除")
        await menu_crud.delete(db, menu_id)

    async def list_treeselect(self, db: AsyncSession) -> list[dict]:
        """返回菜单下拉树(给角色分配菜单用)"""
        all_menus = await menu_crud.list_all(db, status="0")
        nodes = [{"id": m.menu_id, "label": m.menu_name, "parent_id": m.parent_id} for m in all_menus]
        return list_to_tree(nodes, id_key="id", parent_key="parent_id", children_key="children")


menu_service = MenuService()

__all__ = ["MenuService", "menu_service"]
