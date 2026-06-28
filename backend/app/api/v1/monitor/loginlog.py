"""登录日志 API"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.response import R
from app.core.decorators import Log, BusinessType
from app.database import get_db
from app.dependencies import CurrentUser
from app.models.system.login_log import SysLoginLog
from app.redis_client import RedisKeys, get_redis
from app.schemas.monitor import LoginLogOut

router = APIRouter(prefix="/loginlog", tags=["监控 - 登录日志"])


@router.get("/list", summary="登录日志列表")
async def list_loginlog(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    user_name: str | None = Query(None),
    status: str | None = Query(None),
    ipaddr: str | None = Query(None),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    base = select(SysLoginLog)
    if user_name:
        base = base.where(SysLoginLog.user_name.like(f"%{user_name}%"))
    if status:
        base = base.where(SysLoginLog.status == status)
    if ipaddr:
        base = base.where(SysLoginLog.ipaddr.like(f"%{ipaddr}%"))

    total_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(total_q)).scalar() or 0

    rows_q = base.order_by(SysLoginLog.info_id.desc()).offset((page_num - 1) * page_size).limit(page_size)
    rows = (await db.execute(rows_q)).scalars().all()

    return R(
        data={
            "total": total,
            "rows": [LoginLogOut.model_validate(r).model_dump(mode="json") for r in rows],
            "page_num": page_num,
            "page_size": page_size,
        }
    )


@router.delete("/clean", summary="清空登录日志")
@Log(title="登录日志", business_type=BusinessType.CLEAN)
async def clean_loginlog(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await db.execute(delete(SysLoginLog))
    await db.commit()
    return R(msg="清空成功")


@router.delete("/{info_ids}", summary="删除登录日志")
@Log(title="登录日志", business_type=BusinessType.DELETE)
async def delete_loginlog(
    info_ids: str, db: AsyncSession = Depends(get_db), user: CurrentUser = None  # type: ignore
) -> dict:
    ids = [int(x) for x in info_ids.split(",") if x.strip()]
    if not ids:
        return R(msg="无需删除")
    await db.execute(delete(SysLoginLog).where(SysLoginLog.info_id.in_(ids)))
    await db.commit()
    return R(msg=f"删除 {len(ids)} 条")


@router.get("/unlock/{username}", summary="解锁登录账号")
@Log(title="登录日志", business_type=BusinessType.FORCE)
async def unlock(username: str, redis=Depends(get_redis)) -> dict:
    """清除 Redis 中该用户的登录锁定状态"""
    lock_key = RedisKeys.LOGIN_LOCK.format(username=username)
    err_key = RedisKeys.LOGIN_ERROR_COUNT.format(username=username)
    deleted_lock = await redis.delete(lock_key)
    deleted_err = await redis.delete(err_key)
    return R(data={"lock_cleared": bool(deleted_lock), "err_count_cleared": bool(deleted_err)})