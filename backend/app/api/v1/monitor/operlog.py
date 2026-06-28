"""操作日志 API"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.response import R
from app.core.decorators import Log, BusinessType
from app.database import get_db
from app.dependencies import CurrentUser
from app.models.system.oper_log import SysOperLog
from app.schemas.monitor import OperLogOut

router = APIRouter(prefix="/operlog", tags=["监控 - 操作日志"])


@router.get("/list", summary="操作日志列表")
async def list_operlog(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    title: str | None = Query(None),
    oper_name: str | None = Query(None),
    business_type: str | None = Query(None),
    status: str | None = Query(None),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    """分页查询操作日志"""
    base = select(SysOperLog)
    if title:
        base = base.where(SysOperLog.title.like(f"%{title}%"))
    if oper_name:
        base = base.where(SysOperLog.oper_name == oper_name)
    if business_type:
        base = base.where(SysOperLog.business_type == business_type)
    if status:
        base = base.where(SysOperLog.status == status)

    # total
    total_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(total_q)).scalar() or 0

    # rows
    rows_q = base.order_by(SysOperLog.oper_id.desc()).offset((page_num - 1) * page_size).limit(page_size)
    rows = (await db.execute(rows_q)).scalars().all()

    return R(
        data={
            "total": total,
            "rows": [OperLogOut.model_validate(r).model_dump(mode="json") for r in rows],
            "page_num": page_num,
            "page_size": page_size,
        }
    )


@router.delete("/clean", summary="清空操作日志")
@Log(title="操作日志", business_type=BusinessType.CLEAN)
async def clean_operlog(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await db.execute(delete(SysOperLog))
    await db.commit()
    return R(msg="清空成功")


@router.delete("/{oper_ids}", summary="删除操作日志")
@Log(title="操作日志", business_type=BusinessType.DELETE)
async def delete_operlog(
    oper_ids: str, db: AsyncSession = Depends(get_db), user: CurrentUser = None  # type: ignore
) -> dict:
    """oper_ids: 逗号分隔,如 "1,2,3" """
    ids = [int(x) for x in oper_ids.split(",") if x.strip()]
    if not ids:
        return R(msg="无需删除")
    await db.execute(delete(SysOperLog).where(SysOperLog.oper_id.in_(ids)))
    await db.commit()
    return R(msg=f"删除 {len(ids)} 条")