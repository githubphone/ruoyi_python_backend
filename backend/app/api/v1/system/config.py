"""参数配置 API

URL 设计(对齐若依 Vue 前端):
- /system/config/list           GET   分页
- /system/config/{id}           GET   详情
- /system/config                POST  新增
- /system/config                PUT   修改 (query: config_id)
- /system/config/{ids}          DELETE 删除
- /system/config/configKey/{key}  GET  按 key 取值(走缓存,业务系统用)
- /system/config/refreshCache   DELETE 刷新全部缓存
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.response import R
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.config import ConfigCreate, ConfigQuery, ConfigUpdate
from app.services.system.config import config_service


router = APIRouter(prefix="/system/config", tags=["系统管理 - 参数配置"])


@router.get("/list", summary="参数配置分页")
async def list_configs(
    q: ConfigQuery = Depends(),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    total, rows = await config_service.list_paged(db, q)
    items = [
        {
            "config_id": r.config_id,
            "config_name": r.config_name,
            "config_key": r.config_key,
            "config_value": r.config_value or "",
            "config_type": r.config_type,
            "remark": r.remark or "",
            "create_time": r.create_time.isoformat() if r.create_time else None,
            "update_time": r.update_time.isoformat() if r.update_time else None,
        }
        for r in rows
    ]
    return R(data={"total": total, "rows": items, "page_num": q.page_num, "page_size": q.page_size})


@router.get("/configKey/{config_key}", summary="按 key 取参数值(走缓存)")
async def get_config_by_key(
    config_key: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    value = await config_service.get_value_by_key(db, config_key)
    return R(data=value)


@router.delete("/refreshCache", summary="刷新全部参数缓存")
async def refresh_config_cache(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    n = await config_service.refresh_cache(db)
    return R(data=n, msg=f"已刷新 {n} 条参数缓存")


@router.get("/{config_id}", summary="参数详情")
async def get_config(
    config_id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await config_service.get(db, config_id)
    return R(
        data={
            "config_id": r.config_id,
            "config_name": r.config_name,
            "config_key": r.config_key,
            "config_value": r.config_value or "",
            "config_type": r.config_type,
            "remark": r.remark or "",
        }
    )


@router.post("", summary="新增参数")
@Log(title="参数管理", business_type=BusinessType.INSERT)
async def create_config(
    payload: ConfigCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await config_service.create(db, payload)
    return R(data={"config_id": r.config_id}, msg="新增成功")


@router.put("", summary="修改参数")
@Log(title="参数管理", business_type=BusinessType.UPDATE)
async def update_config(
    payload: ConfigUpdate,
    config_id: int = Query(..., description="参数ID"),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    await config_service.update(db, config_id, payload)
    return R(msg="修改成功")


@router.delete("/{config_ids}", summary="删除参数")
@Log(title="参数管理", business_type=BusinessType.DELETE)
async def delete_configs(
    config_ids: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    n = await config_service.delete(db, config_ids)
    return R(msg=f"删除 {n} 条")