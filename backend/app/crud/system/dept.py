"""部门 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import CRUDBase
from app.models.system.dept import SysDept
from app.schemas.system.dept import DeptCreate, DeptUpdate


class CRUDDept(CRUDBase[SysDept, DeptCreate, DeptUpdate]):
    async def list_all(
        self,
        db: AsyncSession,
        dept_name: str | None = None,
        status: str | None = None,
    ) -> Sequence[SysDept]:
        stmt = select(SysDept)
        if dept_name:
            stmt = stmt.where(SysDept.dept_name.like(f"%{dept_name}%"))
        if status:
            stmt = stmt.where(SysDept.status == status)
        stmt = stmt.order_by(SysDept.parent_id.asc(), SysDept.order_num.asc())
        return (await db.execute(stmt)).scalars().all()

    async def has_child(self, db: AsyncSession, dept_id: int) -> bool:
        stmt = select(func.count()).select_from(SysDept).where(SysDept.parent_id == dept_id, SysDept.del_flag == "0")
        return ((await db.execute(stmt)).scalar() or 0) > 0

    async def check_name_unique(self, db: AsyncSession, dept_name: str, parent_id: int, exclude_id: int | None = None) -> bool:
        stmt = select(SysDept.dept_id).where(SysDept.dept_name == dept_name, SysDept.parent_id == parent_id, SysDept.del_flag == "0")
        if exclude_id is not None:
            stmt = stmt.where(SysDept.dept_id != exclude_id)
        return (await db.execute(stmt)).first() is None

    async def build_ancestors(self, db: AsyncSession, parent_id: int) -> str:
        """根据 parent_id 算出 ancestors 字符串"""
        if not parent_id:
            return "0"
        result = await db.execute(select(SysDept.ancestors, SysDept.parent_id).where(SysDept.dept_id == parent_id))
        row = result.first()
        if row is None:
            return "0"
        parent_ancestors = row[0] or "0"
        return f"{parent_ancestors},{parent_id}"


dept_crud = CRUDDept(SysDept)

__all__ = ["CRUDDept", "dept_crud"]
