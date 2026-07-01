"""菜单管理 API"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.exceptions import BusinessException
from app.core.response import R
from app.crud.system.menu import menu_crud
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.menu import MenuCreate, MenuUpdate
from app.services.system.menu import menu_service

router = APIRouter(prefix="/system/menu", tags=["系统管理 - 菜单"])


@router.get("/list", summary="菜单列表")
async def list_menus(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    menu_name: str | None = Query(None),
    status: str | None = Query(None),
) -> dict:
    rows = await menu_crud.list_all(db, menu_name=menu_name, status=status)
    items = [
        {
            "menu_id": r.menu_id,
            "menu_name": r.menu_name,
            "parent_id": r.parent_id,
            "order_num": r.order_num,
            "path": r.path or "",
            "component": r.component or "",
            "query": r.query or "",
            "is_frame": r.is_frame,
            "is_cache": r.is_cache,
            "menu_type": r.menu_type,
            "visible": r.visible,
            "status": r.status,
            "perms": r.perms or "",
            "icon": r.icon or "#",
            "remark": r.remark or "",
            "create_time": r.create_time.isoformat() if r.create_time else None,
        }
        for r in rows
    ]
    return R(data=items)


@router.get("/treeselect", summary="菜单下拉树")
async def menu_treeselect(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    tree = await menu_service.list_treeselect(db)
    return R(data=tree)


@router.get("/detail/{menu_id}", summary="菜单详情")
async def get_menu_detail(menu_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    m = await menu_crud.get_by_id(db, menu_id)
    if m is None:
        raise BusinessException("菜单不存在")
    return R(
        data={
            "menu_id": m.menu_id,
            "menu_name": m.menu_name,
            "parent_id": m.parent_id,
            "order_num": m.order_num,
            "path": m.path or "",
            "component": m.component or "",
            "query": m.query or "",
            "is_frame": m.is_frame,
            "is_cache": m.is_cache,
            "menu_type": m.menu_type,
            "visible": m.visible,
            "status": m.status,
            "perms": m.perms or "",
            "icon": m.icon or "#",
            "remark": m.remark or "",
        }
    )


@router.post("", summary="新增菜单")
@Log(title="菜单管理", business_type=BusinessType.INSERT)
async def create_menu(payload: MenuCreate, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    m = await menu_service.create(db, payload)
    return R(data={"menu_id": m.menu_id}, msg="新增成功")


@router.put("", summary="修改菜单")
@Log(title="菜单管理", business_type=BusinessType.UPDATE)
async def update_menu(payload: MenuUpdate, menu_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await menu_service.update(db, menu_id, payload)
    return R(msg="修改成功")


@router.delete("/{menu_id}", summary="删除菜单")
@Log(title="菜单管理", business_type=BusinessType.DELETE)
async def delete_menu(menu_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await menu_service.delete(db, menu_id)
    return R(msg="删除成功")
