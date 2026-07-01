"""岗位管理 API"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.response import R
from app.crud.system.post import post_crud
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.post import PostCreate, PostUpdate
from app.services.system.post import post_service

router = APIRouter(prefix="/system/post", tags=["系统管理 - 岗位"])


@router.get("/list", summary="岗位列表")
async def list_posts(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    post_code: str | None = Query(None),
    post_name: str | None = Query(None),
    status: str | None = Query(None),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    from sqlalchemy import or_

    from app.models.system.post import SysPost

    filters = []
    if post_code:
        filters.append(SysPost.post_code.like(f"%{post_code}%"))
    if post_name:
        filters.append(SysPost.post_name.like(f"%{post_name}%"))
    if status:
        filters.append(SysPost.status == status)
    total, rows = await post_crud.list_paged(db, page_num, page_size, filters=filters)
    items = [
        {
            "post_id": r.post_id,
            "post_code": r.post_code,
            "post_name": r.post_name,
            "post_sort": r.post_sort,
            "status": r.status,
            "remark": r.remark or "",
            "create_time": r.create_time.isoformat() if r.create_time else None,
        }
        for r in rows
    ]
    return R(data={"total": total, "rows": items, "page_num": page_num, "page_size": page_size})


@router.get("/all", summary="全部岗位(下拉用)")
async def list_all_posts(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    rows = await post_crud.list_all(db)
    return R(data=[{"post_id": r.post_id, "post_name": r.post_name, "post_code": r.post_code} for r in rows])


@router.post("", summary="新增岗位")
@Log(title="岗位管理", business_type=BusinessType.INSERT)
async def create_post(payload: PostCreate, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    p = await post_service.create(db, payload)
    return R(data={"post_id": p.post_id}, msg="新增成功")


@router.put("", summary="修改岗位")
@Log(title="岗位管理", business_type=BusinessType.UPDATE)
async def update_post(payload: PostUpdate, post_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await post_service.update(db, post_id, payload)
    return R(msg="修改成功")


@router.delete("/{post_ids}", summary="删除岗位")
@Log(title="岗位管理", business_type=BusinessType.DELETE)
async def delete_posts(post_ids: str, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    ids = [int(x) for x in post_ids.split(",") if x.strip()]
    for pid in ids:
        await post_service.delete(db, pid)
    return R(msg=f"删除 {len(ids)} 个岗位")
