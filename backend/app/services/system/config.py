"""参数配置服务层

- 读:走 Redis 缓存 (key: config:{key})
- 写:同步落 DB + 失效缓存
"""
from __future__ import annotations

from typing import Sequence

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import BusinessException
from app.crud.system.config import config_crud
from app.models.system.config import SysConfig
from app.redis_client import RedisKeys, redis_client, redis_get_json, redis_set_json
from app.schemas.system.config import ConfigCreate, ConfigQuery, ConfigUpdate


async def _invalidate(config_key: str) -> None:
    try:
        await redis_client.delete(RedisKeys.CONFIG_CACHE.format(key=config_key))
    except Exception as e:
        logger.warning(f"[config] 失效缓存失败 (key={config_key}): {e}")


class ConfigService:
    async def list_paged(self, db: AsyncSession, q: ConfigQuery) -> tuple[int, Sequence[SysConfig]]:
        return await config_crud.list_paged(db, q)

    async def get(self, db: AsyncSession, config_id: int) -> SysConfig:
        c = await config_crud.get_by_id(db, config_id)
        if c is None:
            raise BusinessException("参数不存在")
        return c

    async def create(self, db: AsyncSession, payload: ConfigCreate) -> SysConfig:
        if not await config_crud.check_key_unique(db, payload.config_key):
            raise BusinessException(f"参数键名 '{payload.config_key}' 已存在")
        return await config_crud.create(db, payload)

    async def update(self, db: AsyncSession, config_id: int, payload: ConfigUpdate) -> SysConfig:
        existing = await config_crud.get_by_id(db, config_id)
        if existing is None:
            raise BusinessException("参数不存在")
        data = payload.model_dump(exclude_unset=True)
        if "config_key" in data and data["config_key"] != existing.config_key:
            if not await config_crud.check_key_unique(db, data["config_key"], exclude_id=config_id):
                raise BusinessException(f"参数键名 '{data['config_key']}' 已存在")
            await _invalidate(existing.config_key)
        if data:
            await config_crud.update(db, config_id, data)
        new_key = data.get("config_key", existing.config_key)
        await _invalidate(new_key)
        return await config_crud.get_by_id(db, config_id)

    async def delete(self, db: AsyncSession, config_ids: str) -> int:
        ids = [int(x) for x in config_ids.split(",") if x.strip()]
        deleted = 0
        for cid in ids:
            c = await config_crud.get_by_id(db, cid)
            if c is None:
                continue
            if c.config_type == "Y":
                raise BusinessException(f"内置参数 '{c.config_key}' 不允许删除")
            await config_crud.delete(db, cid)
            await _invalidate(c.config_key)
            deleted += 1
        return deleted

    async def get_value_by_key(self, db: AsyncSession, config_key: str) -> str:
        """按 key 取参数值(走缓存)

        常用于 sys.user.initPassword 这种全局开关读取
        """
        cache_key = RedisKeys.CONFIG_CACHE.format(key=config_key)
        cached = await redis_get_json(cache_key)
        if cached is not None and isinstance(cached, dict) and "config_value" in cached:
            return cached.get("config_value") or ""
        c = await config_crud.get_by_key(db, config_key)
        if c is None:
            return ""
        await redis_set_json(cache_key, {"config_value": c.config_value or "", "config_id": c.config_id}, expire=settings.CONFIG_CACHE_EXPIRE)
        return c.config_value or ""

    async def refresh_cache(self, db: AsyncSession) -> int:
        """刷新所有参数缓存(供前端「刷新缓存」按钮调用)"""
        all_cfg = await config_crud.list_all(db)
        for c in all_cfg:
            await redis_set_json(
                RedisKeys.CONFIG_CACHE.format(key=c.config_key),
                {"config_value": c.config_value or "", "config_id": c.config_id},
                expire=settings.CONFIG_CACHE_EXPIRE,
            )
        return len(all_cfg)


config_service = ConfigService()

__all__ = ["ConfigService", "config_service"]