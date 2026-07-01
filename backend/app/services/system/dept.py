"""部门服务层"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessException
from app.crud.system.dept import dept_crud
from app.models.system.dept import SysDept
from app.schemas.system.dept import DeptCreate, DeptUpdate
from app.utils.tree import list_to_tree


class DeptService:
    async def create(self, db: AsyncSession, payload: DeptCreate) -> SysDept:
        if not await dept_crud.check_name_unique(db, payload.dept_name, payload.parent_id):
            raise BusinessException(f"同级部门下已存在名称 '{payload.dept_name}'")
        ancestors = await dept_crud.build_ancestors(db, payload.parent_id)
        data = payload.model_dump()
        data["ancestors"] = ancestors
        return await dept_crud.create(db, data)

    async def update(self, db: AsyncSession, dept_id: int, payload: DeptUpdate) -> SysDept | None:
        existing = await dept_crud.get_by_id(db, dept_id)
        if existing is None:
            raise BusinessException("部门不存在")
        data = payload.model_dump(exclude_unset=True)
        if "parent_id" in data and data["parent_id"] != existing.parent_id:
            data["ancestors"] = await dept_crud.build_ancestors(db, data["parent_id"])
        if data:
            await dept_crud.update(db, dept_id, data)
        return await dept_crud.get_by_id(db, dept_id)

    async def delete(self, db: AsyncSession, dept_id: int) -> None:
        if await dept_crud.has_child(db, dept_id):
            raise BusinessException("存在下级部门,不允许删除")
        await dept_crud.delete(db, dept_id)

    async def list_treeselect(self, db: AsyncSession) -> list[dict]:
        all_dept = await dept_crud.list_all(db, status="0")
        nodes = [{"id": d.dept_id, "label": d.dept_name, "parent_id": d.parent_id} for d in all_dept]
        return list_to_tree(nodes, id_key="id", parent_key="parent_id", children_key="children")


dept_service = DeptService()

__all__ = ["DeptService", "dept_service"]
