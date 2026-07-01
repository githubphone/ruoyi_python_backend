"""字典管理 API

URL 设计(对齐若依 Vue 前端期望):
- /system/dict/type/list    GET   类型分页
- /system/dict/type/{id}    GET   类型详情
- /system/dict/type         POST  新增类型
- /system/dict/type         PUT   修改类型 (query: dict_id)
- /system/dict/type/{ids}   DELETE 删除类型
- /system/dict/type/optionselect  GET  所有启用类型(下拉)
- /system/dict/data/list    GET   数据分页
- /system/dict/data/{id}    GET   数据详情
- /system/dict/data         POST  新增数据
- /system/dict/data         PUT   修改数据 (query: dict_code)
- /system/dict/data/{ids}   DELETE 删除数据
- /system/dict/data/type/{type}  GET  按类型取所有启用项(走缓存,前端 DictTag 用)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.response import R
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.dict import (
    DictDataCreate,
    DictDataQuery,
    DictDataUpdate,
    DictTypeCreate,
    DictTypeQuery,
    DictTypeUpdate,
)
from app.services.system.dict import dict_data_service, dict_type_service


# ===== 类型(Type) =====
type_router = APIRouter(prefix="/system/dict/type", tags=["系统管理 - 字典类型"])


@type_router.get("/list", summary="字典类型分页")
async def list_dict_types(
    q: DictTypeQuery = Depends(),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    total, rows = await dict_type_service.list_paged(db, q)
    items = [
        {
            "dict_id": r.dict_id,
            "dict_name": r.dict_name,
            "dict_type": r.dict_type,
            "status": r.status,
            "remark": r.remark or "",
            "create_time": r.create_time.isoformat() if r.create_time else None,
            "update_time": r.update_time.isoformat() if r.update_time else None,
        }
        for r in rows
    ]
    return R(data={"total": total, "rows": items, "page_num": q.page_num, "page_size": q.page_size})


@type_router.get("/optionselect", summary="字典类型下拉选项")
async def optionselect_dict_types(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    rows = await dict_type_service.optionselect(db)
    return R(data=[{"dict_id": r.dict_id, "dict_name": r.dict_name, "dict_type": r.dict_type} for r in rows])


@type_router.get("/{dict_id}", summary="字典类型详情")
async def get_dict_type(
    dict_id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await dict_type_service.get(db, dict_id)
    return R(
        data={
            "dict_id": r.dict_id,
            "dict_name": r.dict_name,
            "dict_type": r.dict_type,
            "status": r.status,
            "remark": r.remark or "",
        }
    )


@type_router.post("", summary="新增字典类型")
@Log(title="字典类型", business_type=BusinessType.INSERT)
async def create_dict_type(
    payload: DictTypeCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await dict_type_service.create(db, payload)
    return R(data={"dict_id": r.dict_id}, msg="新增成功")


@type_router.put("", summary="修改字典类型")
@Log(title="字典类型", business_type=BusinessType.UPDATE)
async def update_dict_type(
    payload: DictTypeUpdate,
    dict_id: int = Query(..., description="字典ID"),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    await dict_type_service.update(db, dict_id, payload)
    return R(msg="修改成功")


@type_router.delete("/{dict_ids}", summary="删除字典类型")
@Log(title="字典类型", business_type=BusinessType.DELETE)
async def delete_dict_type(
    dict_ids: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    for did in [int(x) for x in dict_ids.split(",") if x.strip()]:
        await dict_type_service.delete(db, did)
    return R(msg="删除成功")


# ===== 数据(Data) =====
data_router = APIRouter(prefix="/system/dict/data", tags=["系统管理 - 字典数据"])


@data_router.get("/list", summary="字典数据分页")
async def list_dict_data(
    q: DictDataQuery = Depends(),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    total, rows = await dict_data_service.list_paged(db, q)
    items = [
        {
            "dict_code": r.dict_code,
            "dict_sort": r.dict_sort,
            "dict_label": r.dict_label,
            "dict_value": r.dict_value,
            "dict_type": r.dict_type,
            "css_class": r.css_class or "",
            "list_class": r.list_class or "default",
            "is_default": r.is_default,
            "status": r.status,
            "remark": r.remark or "",
        }
        for r in rows
    ]
    return R(data={"total": total, "rows": items, "page_num": q.page_num, "page_size": q.page_size})


@data_router.get("/type/{dict_type}", summary="按类型查字典(走 Redis 缓存)")
async def list_dict_data_by_type(
    dict_type: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    data = await dict_data_service.list_by_type_cached(db, dict_type)
    return R(data=data)


@data_router.get("/{dict_code}", summary="字典数据详情")
async def get_dict_data(
    dict_code: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await dict_data_service.get(db, dict_code)
    return R(
        data={
            "dict_code": r.dict_code,
            "dict_sort": r.dict_sort,
            "dict_label": r.dict_label,
            "dict_value": r.dict_value,
            "dict_type": r.dict_type,
            "css_class": r.css_class or "",
            "list_class": r.list_class or "default",
            "is_default": r.is_default,
            "status": r.status,
            "remark": r.remark or "",
        }
    )


@data_router.post("", summary="新增字典数据")
@Log(title="字典数据", business_type=BusinessType.INSERT)
async def create_dict_data(
    payload: DictDataCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    r = await dict_data_service.create(db, payload)
    return R(data={"dict_code": r.dict_code}, msg="新增成功")


@data_router.put("", summary="修改字典数据")
@Log(title="字典数据", business_type=BusinessType.UPDATE)
async def update_dict_data(
    payload: DictDataUpdate,
    dict_code: int = Query(..., description="字典编码"),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    await dict_data_service.update(db, dict_code, payload)
    return R(msg="修改成功")


@data_router.delete("/{dict_codes}", summary="删除字典数据")
@Log(title="字典数据", business_type=BusinessType.DELETE)
async def delete_dict_data(
    dict_codes: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
) -> dict:
    for code in [int(x) for x in dict_codes.split(",") if x.strip()]:
        await dict_data_service.delete(db, code)
    return R(msg="删除成功")