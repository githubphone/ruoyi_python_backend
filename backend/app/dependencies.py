"""FastAPI 全局依赖:获取当前用户等"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedException
from app.core.security import decode_token
from app.database import get_db
from app.models.system.user import SysUser
from app.redis_client import get_redis
from app.services.system.online import is_token_blacklisted


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
) -> SysUser:
    """从 Authorization 头解析 JWT 并加载用户

    校验顺序:
    1. Authorization 头格式
    2. JWT 签名 + 过期(jose 内部处理)
    3. 黑名单(被强退的 token 直接拒)
    4. DB 里的用户存在 + 未停用
    """
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedException("未提供有效的认证令牌")

    token = authorization.split(" ", 1)[1]

    # 黑名单检查:Redis 不可用时降级放行(避免因为缓存挂了所有用户登出)
    try:
        if await is_token_blacklisted(redis, token):
            raise UnauthorizedException("您的登录状态已失效,请重新登录")
    except UnauthorizedException:
        raise
    except Exception:
        pass

    payload = decode_token(token)

    user_id = payload.get("user_id")
    if not user_id:
        raise UnauthorizedException("令牌内容无效")

    result = await db.execute(select(SysUser).where(SysUser.user_id == user_id, SysUser.del_flag == "0"))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedException("用户不存在或已删除")
    if user.status != "0":
        raise UnauthorizedException("账号已停用")

    return user


CurrentUser = Annotated[SysUser, Depends(get_current_user)]