"""在线用户 API(强退管理)

- GET    /online/list   - 在线用户分页
- DELETE /online/{tokenId} - 强退单个会话
- DELETE /online       - 批量强退(tokenIds 逗号分隔,body 传)
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Query
from pydantic import BaseModel

from app.core.decorators import BusinessType, Log
from app.core.response import R
from app.dependencies import CurrentUser
from app.redis_client import get_redis
from app.services.system.online import force_logout, list_online_users

router = APIRouter(prefix="/online", tags=["监控 - 在线用户"])


@router.get("/list", summary="在线用户列表")
async def list_online(
    ipaddr: str | None = Query(None, description="登录 IP(模糊)"),
    user_name: str | None = Query(None, description="登录账号(精确)"),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=200),
    redis=Depends(get_redis),
) -> dict:
    """分页查询当前在线会话(基于 Redis SCAN)"""
    data = await list_online_users(
        redis,
        ipaddr=ipaddr,
        user_name=user_name,
        page_num=page_num,
        page_size=page_size,
    )
    return R(data=data)


@router.delete("/{token_id}", summary="强退单个用户")
@Log(title="在线用户", business_type=BusinessType.FORCE)
async def force_logout_one(
    token_id: str,
    redis=Depends(get_redis),
) -> dict:
    """强退:删除在线会话 + 把 token 拉黑(后续请求会被 401 拒)

    token_id: 即登录返回的完整 token 字符串
    """
    ok = await force_logout(redis, token_id)
    if not ok:
        return R(msg="会话不存在或已过期")
    return R(msg="强退成功")


class BatchForceLogoutBody(BaseModel):
    """批量强退请求体"""

    tokenIds: list[str]


@router.delete("", summary="批量强退")
@Log(title="在线用户", business_type=BusinessType.FORCE)
async def force_logout_batch(
    body: BatchForceLogoutBody = Body(...),
    redis=Depends(get_redis),
) -> dict:
    """批量强退"""
    if not body.tokenIds:
        return R(msg="无 tokenIds")
    n = 0
    for t in body.tokenIds:
        if t and await force_logout(redis, t):
            n += 1
    return R(msg=f"强退 {n} 个会话", data={"forced": n, "total": len(body.tokenIds)})
