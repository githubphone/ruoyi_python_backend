"""字典服务层(dict_type + dict_data)

特性:
- dict_data 按 dict_type 用 Redis 缓存,读取 O(1)
- 写入 / 更新 / 删除时主动失效缓存(保证最终一致)
- 字典类型本身不带缓存(管理后台列表用,数据量小)
"""
from __future__ import annotations

from typing import Sequence

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import BusinessException
from app.crud.system.dict_data import dict_data_crud
from app.crud.system.dict_type import dict_type_crud
from app.models.system.dict_data import SysDictData
from app.models.system.dict_type import SysDictType
from app.redis_client import RedisKeys, redis_client, redis_get_json, redis_set_json
from app.schemas.system.dict import (
    DictDataCreate,
    DictDataUpdate,
    DictTypeCreate,
    DictTypeQuery,
    DictTypeUpdate,
)


def _serialize_dict_data(items: Sequence[SysDictData]) -> list[dict]:
    """把 ORM 对象转成可缓存的 dict 列表"""
    return [
        {
            "dict_code": x.dict_code,
            "dict_sort": x.dict_sort,
            "dict_label": x.dict_label,
            "dict_value": x.dict_value,
            "dict_type": x.dict_type,
            "css_class": x.css_class or "",
            "list_class": x.list_class or "default",
            "is_default": x.is_default,
            "status": x.status,
            "remark": x.remark or "",
        }
        for x in items
    ]


async def _invalidate_dict_cache(dict_type: str) -> None:
    try:
        await redis_client.delete(RedisKeys.DICT_CACHE.format(type=dict_type))
    except Exception as e:
        logger.warning(f"[dict] 失效缓存失败 (type={dict_type}): {e}")


class DictTypeService:
    async def list_paged(self, db: AsyncSession, q: DictTypeQuery) -> tuple[int, Sequence[SysDictType]]:
        return await dict_type_crud.list_paged(db, q)

    async def get(self, db: AsyncSession, dict_id: int) -> SysDictType:
        d = await dict_type_crud.get_by_id(db, dict_id)
        if d is None:
            raise BusinessException("字典类型不存在")
        return d

    async def create(self, db: AsyncSession, payload: DictTypeCreate) -> SysDictType:
        if not await dict_type_crud.check_type_unique(db, payload.dict_type):
            raise BusinessException(f"字典类型 '{payload.dict_type}' 已存在")
        return await dict_type_crud.create(db, payload)

    async def update(self, db: AsyncSession, dict_id: int, payload: DictTypeUpdate) -> SysDictType:
        existing = await dict_type_crud.get_by_id(db, dict_id)
        if existing is None:
            raise BusinessException("字典类型不存在")
        data = payload.model_dump(exclude_unset=True)
        if "dict_type" in data and data["dict_type"] != existing.dict_type:
            if not await dict_type_crud.check_type_unique(db, data["dict_type"], exclude_id=dict_id):
                raise BusinessException(f"字典类型 '{data['dict_type']}' 已存在")
            # 类型变了 → 老缓存失效
            await _invalidate_dict_cache(existing.dict_type)
        if data:
            await dict_type_crud.update(db, dict_id, data)
        return await dict_type_crud.get_by_id(db, dict_id)

    async def delete(self, db: AsyncSession, dict_id: int) -> None:
        d = await dict_type_crud.get_by_id(db, dict_id)
        if d is None:
            return
        # 检查有没有挂字典数据
        data_count = await dict_data_crud.list_by_type(db, d.dict_type)
        if data_count:
            raise BusinessException(f"字典类型下还有 {len(data_count)} 条数据,不允许删除")
        await dict_type_crud.delete(db, dict_id)

    async def optionselect(self, db: AsyncSession) -> list[SysDictType]:
        """给前端下拉用:所有启用的字典类型"""
        return await dict_type_crud.list_all_enabled(db)


class DictDataService:
    async def list_paged(self, db: AsyncSession, q):
        return await dict_data_crud.list_paged(db, q)

    async def get(self, db: AsyncSession, dict_code: int) -> SysDictData:
        d = await dict_data_crud.get_by_id(db, dict_code)
        if d is None:
            raise BusinessException("字典数据不存在")
        return d

    async def create(self, db: AsyncSession, payload: DictDataCreate) -> SysDictData:
        # 校验 dict_type 必须存在
        if not await dict_type_crud.get_by_type(db, payload.dict_type):
            raise BusinessException(f"字典类型 '{payload.dict_type}' 不存在")
        obj = await dict_data_crud.create(db, payload)
        await _invalidate_dict_cache(payload.dict_type)
        return obj

    async def update(self, db: AsyncSession, dict_code: int, payload: DictDataUpdate) -> SysDictData:
        existing = await dict_data_crud.get_by_id(db, dict_code)
        if existing is None:
            raise BusinessException("字典数据不存在")
        data = payload.model_dump(exclude_unset=True)
        # dict_type 改了 → 老的缓存要清
        if "dict_type" in data and data["dict_type"] != existing.dict_type:
            if not await dict_type_crud.get_by_type(db, data["dict_type"]):
                raise BusinessException(f"字典类型 '{data['dict_type']}' 不存在")
            await _invalidate_dict_cache(existing.dict_type)
        if data:
            await dict_data_crud.update(db, dict_code, data)
        # 不管 dict_type 改没改,自己这条 type 的缓存都要清
        new_type = data.get("dict_type", existing.dict_type)
        await _invalidate_dict_cache(new_type)
        return await dict_data_crud.get_by_id(db, dict_code)

    async def delete(self, db: AsyncSession, dict_code: int) -> None:
        existing = await dict_data_crud.get_by_id(db, dict_code)
        if existing is None:
            return
        await dict_data_crud.delete(db, dict_code)
        await _invalidate_dict_cache(existing.dict_type)

    async def list_by_type_cached(self, db: AsyncSession, dict_type: str) -> list[dict]:
        """按类型查字典数据(带 Redis 缓存)

        命中:直接返回 Redis JSON
        未命中:查 DB + 写 Redis (默认 3600s)
        """
        cache_key = RedisKeys.DICT_CACHE.format(type=dict_type)
        cached = await redis_get_json(cache_key)
        if cached is not None:
            return cached
        rows = await dict_data_crud.list_by_type(db, dict_type)
        data = _serialize_dict_data(rows)
        await redis_set_json(cache_key, data, expire=settings.DICT_CACHE_EXPIRE)
        return data


dict_type_service = DictTypeService()
dict_data_service = DictDataService()

__all__ = ["DictTypeService", "DictDataService", "dict_type_service", "dict_data_service"]