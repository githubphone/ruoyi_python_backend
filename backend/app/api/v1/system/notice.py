"""通知公告 API

URL 设计(对齐若依 Vue 前端期望):
- /system/notice/list      GET   分页
- /system/notice/listTop   GET   首页 widget 用(最新 N 条 status=0)
- /system/notice/{id}      GET   详情
- /system/notice           POST  新增
- /system/notice           PUT   修改 (query: notice_id)
- /system/notice/{ids}     DELETE 批量删除
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.response import R
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.notice import NoticeCreate, NoticeQuery, NoticeUpdate
from app.services.system.notice import notice_service


router = APIRouter(prefix="/system/notice", tags=["系统管理 - 通知公告"])


def _to_dict(n) -> dict:
    return {
        "notice_id": n.notice_id,
        "notice_title": n.notice_title,
        "notice_type": n.notice_type,
        "notice_content": n.notice_content or "",
        "status": n.status,
        "create_by": n.create_by or "",
        "create_time": n.create_time.isoformat() if n.create_time else None,
        "update_by": n.update_by or "",
        "update_time": n.update_time.isoformat() if n.update_time else None,
        "remark": n.remark or "",
    }


@router.get("/list", summary="通知公告分页")
async def list_notices(
    q: NoticeQuery = Depends(),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    total, rows = await notice_service.list_paged(db, q)
    return R(data={"total": total, "rows": [_to_dict(r) for r in rows], "page_num": q.page_num, "page_size": q.page_size})


@router.get("/listTop", summary="首页 widget:最新 N 条正常公告")
async def list_top_notices(
    limit: int = Query(10, ge=1, le=50, description="返回条数"),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    rows = await notice_service.list_top(db, limit=limit)
    return R(data=[_to_dict(r) for r in rows])


@router.get("/{notice_id}", summary="通知公告详情")
async def get_notice(
    notice_id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    n = await notice_service.get(db, notice_id)
    return R(data=_to_dict(n))


@router.post("", summary="新增通知公告")
@Log(title="通知公告", business_type=BusinessType.INSERT)
async def create_notice(
    payload: NoticeCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    n = await notice_service.create(db, payload, current_user_name=user.user_name if user else None)
    return R(data={"notice_id": n.notice_id}, msg="新增成功")


@router.put("", summary="修改通知公告")
@Log(title="通知公告", business_type=BusinessType.UPDATE)
async def update_notice(
    payload: NoticeUpdate,
    notice_id: int = Query(..., description="公告ID"),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    await notice_service.update(db, notice_id, payload, current_user_name=user.user_name if user else None)
    return R(msg="修改成功")


@router.delete("/{notice_ids}", summary="删除通知公告(支持批量)")
@Log(title="通知公告", business_type=BusinessType.DELETE)
async def delete_notices(
    notice_ids: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    n = await notice_service.delete(db, notice_ids)
    return R(msg=f"删除 {n} 条")