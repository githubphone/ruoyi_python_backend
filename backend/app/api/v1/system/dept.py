"""部门管理 API"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.exceptions import BusinessException
from app.core.response import R
from app.crud.system.dept import dept_crud
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.dept import DeptCreate, DeptUpdate
from app.services.system.dept import dept_service
from app.utils.tree import list_to_tree

router = APIRouter(prefix="/system/dept", tags=["系统管理 - 部门"])


@router.get("/list", summary="部门列表")
async def list_depts(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    dept_name: str | None = Query(None),
    status: str | None = Query(None),
) -> dict:
    rows = await dept_crud.list_all(db, dept_name=dept_name, status=status)
    nodes = [
        {
            "dept_id": r.dept_id,
            "parent_id": r.parent_id,
            "ancestors": r.ancestors or "",
            "dept_name": r.dept_name,
            "order_num": r.order_num,
            "leader": r.leader or "",
            "phone": r.phone or "",
            "email": r.email or "",
            "status": r.status,
            "create_time": r.create_time.isoformat() if r.create_time else None,
        }
        for r in rows
    ]
    return R(data=nodes)


@router.get("/treeselect", summary="部门下拉树")
async def dept_treeselect(db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    tree = await dept_service.list_treeselect(db)
    return R(data=tree)


@router.get("/detail/{dept_id}", summary="部门详情")
async def get_dept_detail(dept_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    d = await dept_crud.get_by_id(db, dept_id)
    if d is None:
        raise BusinessException("部门不存在")
    return R(
        data={
            "dept_id": d.dept_id,
            "parent_id": d.parent_id,
            "ancestors": d.ancestors or "",
            "dept_name": d.dept_name,
            "order_num": d.order_num,
            "leader": d.leader or "",
            "phone": d.phone or "",
            "email": d.email or "",
            "status": d.status,
        }
    )


@router.post("", summary="新增部门")
@Log(title="部门管理", business_type=BusinessType.INSERT)
async def create_dept(payload: DeptCreate, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    d = await dept_service.create(db, payload)
    return R(data={"dept_id": d.dept_id}, msg="新增成功")


@router.put("", summary="修改部门")
@Log(title="部门管理", business_type=BusinessType.UPDATE)
async def update_dept(payload: DeptUpdate, dept_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await dept_service.update(db, dept_id, payload)
    return R(msg="修改成功")


@router.delete("/{dept_id}", summary="删除部门")
@Log(title="部门管理", business_type=BusinessType.DELETE)
async def delete_dept(dept_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await dept_service.delete(db, dept_id)
    return R(msg="删除成功")
