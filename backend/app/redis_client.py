"""Redis 异步客户端"""

from __future__ import annotations

from typing import Any

import redis.asyncio as aioredis

from app.config import settings

# 全局连接池
redis_client: aioredis.Redis = aioredis.from_url(
    settings.REDIS_URL,
    max_connections=settings.REDIS_MAX_CONNECTIONS,
    decode_responses=True,
    encoding="utf-8",
)


async def get_redis() -> aioredis.Redis:
    """FastAPI 依赖:获取 Redis 客户端"""
    return redis_client


async def close_redis() -> None:
    """关闭连接池"""
    await redis_client.aclose()


# 常用工具方法
class RedisKeys:
    """统一的 Redis key 前缀"""

    CAPTCHA = "captcha:{uuid}"  # 验证码
    LOGIN_LOCK = "login:lock:{username}"  # 登录锁定
    LOGIN_ERROR_COUNT = "login:err:{username}"  # 登录错误次数
    DICT_CACHE = "dict:{type}"  # 字典缓存
    CONFIG_CACHE = "config:{key}"  # 参数缓存
    JWT_BLACKLIST = "jwt:blacklist:{token}"  # JWT 黑名单
    ONLINE_USER = "online:user:{token}"  # 在线用户
    DEPT_CACHE = "dept:{id}"  # 部门缓存
    USER_CACHE = "user:{id}"  # 用户缓存


async def redis_set_json(key: str, value: Any, expire: int | None = None) -> None:
    """存 JSON 值"""
    import json

    await redis_client.set(key, json.dumps(value, default=str), ex=expire)


async def redis_get_json(key: str) -> Any | None:
    """读 JSON 值"""
    import json

    raw = await redis_client.get(key)
    if raw is None:
        return None
    return json.loads(raw)