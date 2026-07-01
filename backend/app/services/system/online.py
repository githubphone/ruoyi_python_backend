"""在线用户 service

数据模型:
- Redis key: online:user:{token}
- value: JSON 字符串,字段见 OnlineUserPayload
- TTL: 与 JWT 剩余有效期一致(默认 12 小时)

职责:
- 登录时 register,登出时 unregister,强退时 force_logout
- 查询在线列表(支持 IP / 用户名过滤 + 分页)
- 强退(单条)会同时把 token 加入黑名单,验证 token 时会被拒
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from loguru import logger

from app.config import settings
from app.models.system.user import SysUser
from app.redis_client import RedisKeys
from app.utils.user_agent import parse_user_agent


def _payload(
    token: str,
    user: SysUser,
    ip: str,
    user_agent: str,
) -> dict[str, Any]:
    """构造在线用户 payload"""
    ua = parse_user_agent(user_agent)
    return {
        "tokenId": token,
        "user_id": user.user_id,
        "user_name": user.user_name,
        "nick_name": user.nick_name,
        "dept_id": user.dept_id,
        "ipaddr": ip or "",
        "login_location": "",  # 后续可接 IP 库
        "browser": ua["browser"],
        "os": ua["os"],
        "login_time": datetime.now().isoformat(timespec="seconds"),
    }


async def register_online_user(
    redis,
    token: str,
    user: SysUser,
    ip: str = "",
    user_agent: str = "",
) -> None:
    """登录成功时注册在线会话

    - TTL = JWT 过期时间
    - 失败不抛异常,只 loguru warning(在线列表是辅助功能)
    """
    try:
        key = RedisKeys.ONLINE_USER.format(token=token)
        payload = _payload(token, user, ip, user_agent)
        ttl = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        await redis.setex(key, ttl, json.dumps(payload, ensure_ascii=False, default=str))
    except Exception as e:
        logger.warning(f"[online] register failed: {e}")


async def unregister_online_user(redis, token: str) -> None:
    """登出时清除在线会话"""
    try:
        key = RedisKeys.ONLINE_USER.format(token=token)
        await redis.delete(key)
    except Exception as e:
        logger.warning(f"[online] unregister failed: {e}")


async def force_logout(redis, token: str) -> bool:
    """强退:删除 online 会话 + 把 token 放入黑名单

    返回是否实际执行了强退(online key 是否原本存在)。
    """
    online_key = RedisKeys.ONLINE_USER.format(token=token)
    existed = await redis.delete(online_key)
    if existed:
        # 黑名单 TTL = JWT 总过期时间(token 自身最多活这么久)
        blacklist_key = RedisKeys.JWT_BLACKLIST.format(token=token)
        ttl = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        await redis.setex(blacklist_key, ttl, "1")
        logger.info(f"[online] force logout token={token[:16]}...")
    return bool(existed)


async def is_token_blacklisted(redis, token: str) -> bool:
    """检查 token 是否在黑名单(被强退)"""
    return bool(await redis.exists(RedisKeys.JWT_BLACKLIST.format(token=token)))


async def list_online_users(
    redis,
    ipaddr: str | None = None,
    user_name: str | None = None,
    page_num: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    """分页查询在线用户

    实现:用 SCAN 遍历 online:user:* key,反序列化 value,内存里过滤 + 分页。
    生产规模(几百个在线)足够;真要百万级再考虑 set 索引。
    """
    items: list[dict[str, Any]] = []
    async for key in redis.scan_iter(match=RedisKeys.ONLINE_USER.format(token="*"), count=200):
        raw = await redis.get(key)
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        if ipaddr and ipaddr not in (data.get("ipaddr") or ""):
            continue
        if user_name and user_name != (data.get("user_name") or ""):
            continue
        # tokenId 用作列表的"主键",前端删除/强退时传回
        items.append(data)

    # 倒序:最新登录在前
    items.sort(key=lambda x: x.get("login_time") or "", reverse=True)

    total = len(items)
    start = (page_num - 1) * page_size
    end = start + page_size
    rows = items[start:end]

    return {"total": total, "rows": rows, "page_num": page_num, "page_size": page_size}
