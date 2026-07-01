"""用户 CRUD"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.data_scope import apply_data_scope
from app.crud import CRUDBase
from app.models.system.dept import SysDept
from app.models.system.post import SysPost
from app.models.system.role import SysRole
from app.models.system.user import SysUser
from app.models.system.user_post import SysUserPost
from app.models.system.user_role import SysUserRole
from app.schemas.system.user import UserCreate, UserQuery, UserUpdate


class CRUDUser(CRUDBase[SysUser, UserCreate, UserUpdate]):
    async def get_by_username(self, db: AsyncSession, user_name: str) -> SysUser | None:
        result = await db.execute(
            select(SysUser).where(SysUser.user_name == user_name, SysUser.del_flag == "0")
        )
        return result.scalar_one_or_none()

    async def list_paged_with_scope(
        self,
        db: AsyncSession,
        current_user: SysUser,
        q: UserQuery,
    ) -> tuple[int, Sequence[SysUser]]:
        """分页查询(带数据权限)"""
        filters = [SysUser.del_flag == "0"]
        if q.user_name:
            filters.append(SysUser.user_name.like(f"%{q.user_name}%"))
        if q.phonenumber:
            filters.append(SysUser.phonenumber.like(f"%{q.phonenumber}%"))
        if q.status:
            filters.append(SysUser.status == q.status)
        if q.dept_id is not None:
            # 包含该部门及子部门
            child_ids = await _dept_subtree_ids(db, q.dept_id)
            if child_ids:
                filters.append(SysUser.dept_id.in_(child_ids))
            else:
                filters.append(SysUser.dept_id == q.dept_id)

        stmt = select(SysUser)
        for f in filters:
            stmt = stmt.where(f)
        # 数据权限
        stmt = await apply_data_scope(db, current_user, stmt, dept_col=SysUser.dept_id, user_id_col=SysUser.user_id)

        # total
        count_q = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_q)).scalar() or 0
        # rows
        stmt = stmt.order_by(SysUser.user_id.asc()).offset((q.page_num - 1) * q.page_size).limit(q.page_size)
        rows = (await db.execute(stmt)).scalars().all()
        return total, rows

    async def get_detail(self, db: AsyncSession, user_id: int) -> dict | None:
        """取详情(含 dept_name / role_ids / post_ids)"""
        user = (await db.execute(select(SysUser).where(SysUser.user_id == user_id))).scalar_one_or_none()
        if user is None:
            return None
        dept_name = ""
        if user.dept_id:
            d = (await db.execute(select(SysDept.dept_name).where(SysDept.dept_id == user.dept_id))).scalar_one_or_none()
            dept_name = d or ""
        role_ids = [r[0] for r in (await db.execute(select(SysUserRole.role_id).where(SysUserRole.user_id == user_id))).all()]
        post_ids = [r[0] for r in (await db.execute(select(SysUserPost.post_id).where(SysUserPost.user_id == user_id))).all()]
        return {
            "user": user,
            "dept_name": dept_name,
            "role_ids": role_ids,
            "post_ids": post_ids,
        }

    async def assign_roles(self, db: AsyncSession, user_id: int, role_ids: list[int]) -> None:
        await db.execute(SysUserRole.__table__.delete().where(SysUserRole.user_id == user_id))
        for rid in role_ids:
            db.add(SysUserRole(user_id=user_id, role_id=rid))
        await db.commit()

    async def assign_posts(self, db: AsyncSession, user_id: int, post_ids: list[int]) -> None:
        await db.execute(SysUserPost.__table__.delete().where(SysUserPost.user_id == user_id))
        for pid in post_ids:
            db.add(SysUserPost(user_id=user_id, post_id=pid))
        await db.commit()

    async def check_user_name_unique(self, db: AsyncSession, user_name: str, exclude_id: int | None = None) -> bool:
        stmt = select(SysUser.user_id).where(SysUser.user_name == user_name, SysUser.del_flag == "0")
        if exclude_id is not None:
            stmt = stmt.where(SysUser.user_id != exclude_id)
        return (await db.execute(stmt)).first() is None


async def _dept_subtree_ids(db: AsyncSession, dept_id: int) -> list[int]:
    """部门 + 所有下级 ID 列表"""
    if dept_id is None or dept_id == 0:
        return []
    rows = (await db.execute(select(SysDept.dept_id, SysDept.ancestors).where(SysDept.del_flag == "0"))).all()
    ids = []
    for did, ancestors in rows:
        anc = (ancestors or "").strip()
        if did == dept_id:
            ids.append(did)
        elif anc:
            parts = [int(x) for x in anc.split(",") if x.strip().isdigit()]
            if dept_id in parts:
                ids.append(did)
    return ids


user_crud = CRUDUser(SysUser)

__all__ = ["CRUDUser", "user_crud"]
