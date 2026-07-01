"""角色管理 API"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.exceptions import BusinessException
from app.core.response import R
from app.crud.system.role import role_crud
from app.database import get_db
from app.dependencies import CurrentUser
from app.models.system.user_role import SysUserRole
from app.schemas.system.role import (
    RoleAssignMenus,
    RoleCreate,
    RoleUpdate,
)
from app.services.system.role import role_service

router = APIRouter(prefix="/system/role", tags=["系统管理 - 角色"])


@router.get("/list", summary="角色列表")
async def list_roles(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    role_name: str | None = Query(None),
    role_key: str | None = Query(None),
    status: str | None = Query(None),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    filters = []
    if role_name:
        filters.append(__import__("app.models.system.role", fromlist=["SysRole"]).SysRole.role_name.like(f"%{role_name}%"))
    if role_key:
        filters.append(__import__("app.models.system.role", fromlist=["SysRole"]).SysRole.role_key.like(f"%{role_key}%"))
    if status:
        filters.append(__import__("app.models.system.role", fromlist=["SysRole"]).SysRole.status == status)
    total, rows = await role_crud.list_paged(db, page_num, page_size, filters=filters)
    items = [
        {
            "role_id": r.role_id,
            "role_name": r.role_name,
            "role_key": r.role_key,
            "role_sort": r.role_sort,
            "data_scope": r.data_scope,
            "status": r.status,
            "remark": r.remark or "",
            "create_time": r.create_time.isoformat() if r.create_time else None,
            "admin": r.role_key == "admin",
        }
        for r in rows
    ]
    return R(data={"total": total, "rows": items, "page_num": page_num, "page_size": page_size})


@router.get("/all", summary="全部角色(下拉用)")
async def list_all_roles(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    rows = await role_crud.list_all(db)
    return R(data=[{"role_id": r.role_id, "role_name": r.role_name, "role_key": r.role_key} for r in rows])


@router.get("/detail/{role_id}", summary="角色详情")
async def get_role_detail(role_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    r = await role_crud.get_by_id(db, role_id)
    if r is None:
        raise BusinessException("角色不存在")
    menu_ids = await role_crud.get_menus(db, role_id)
    dept_ids = await role_crud.get_depts(db, role_id)
    return R(
        data={
            "role_id": r.role_id,
            "role_name": r.role_name,
            "role_key": r.role_key,
            "role_sort": r.role_sort,
            "data_scope": r.data_scope,
            "status": r.status,
            "remark": r.remark or "",
            "menu_ids": menu_ids,
            "dept_ids": dept_ids,
        }
    )


@router.post("", summary="新增角色")
@Log(title="角色管理", business_type=BusinessType.INSERT)
async def create_role(payload: RoleCreate, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    r = await role_service.create(db, payload)
    return R(data={"role_id": r.role_id}, msg="新增成功")


@router.put("", summary="修改角色")
@Log(title="角色管理", business_type=BusinessType.UPDATE)
async def update_role(payload: RoleUpdate, role_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await role_service.update(db, role_id, payload)
    return R(msg="修改成功")


@router.delete("/{role_ids}", summary="删除角色")
@Log(title="角色管理", business_type=BusinessType.DELETE)
async def delete_roles(role_ids: str, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    ids = [int(x) for x in role_ids.split(",") if x.strip()]
    for rid in ids:
        await role_service.delete(db, rid)
    return R(msg=f"删除 {len(ids)} 个角色")


@router.put("/assignMenus", summary="分配菜单")
@Log(title="角色管理", business_type=BusinessType.GRANT)
async def assign_menus(payload: RoleAssignMenus, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await role_crud.set_menus(db, payload.role_id, payload.menu_ids)
    return R(msg="分配成功")


@router.get("/assignedUsers/{role_id}", summary="该角色已分配的用户 ID")
async def assigned_users(role_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    rows = (await db.execute(select(SysUserRole.user_id).where(SysUserRole.role_id == role_id))).all()
    return R(data={"user_ids": [r[0] for r in rows]})
