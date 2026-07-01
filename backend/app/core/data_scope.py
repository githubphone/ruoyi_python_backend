"""数据权限范围过滤器(若依 5 种 scope)

- 1 全部数据权限
- 2 自定数据权限(角色绑定部门)
- 3 本部门数据权限
- 4 本部门及以下数据权限
- 5 仅本人数据权限

用法:
    query = apply_data_scope(db, current_user, query, dept_col=SysUser.dept_id)

超级管理员 (user_id == 1) 默认跳过所有过滤。
"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement
from sqlalchemy.sql.selectable import Select

from app.models.system.dept import SysDept
from app.models.system.role import SysRole
from app.models.system.role_dept import SysRoleDept
from app.models.system.user import SysUser
from app.models.system.user_role import SysUserRole

# scope 取值常量
DATA_SCOPE_ALL = "1"
DATA_SCOPE_CUSTOM = "2"
DATA_SCOPE_DEPT = "3"
DATA_SCOPE_DEPT_AND_CHILD = "4"
DATA_SCOPE_SELF = "5"


async def get_user_roles(db: AsyncSession, user_id: int) -> Sequence[SysRole]:
    """获取用户的所有角色(JOIN sys_user_role)"""
    result = await db.execute(
        select(SysRole)
        .join(SysUserRole, SysUserRole.role_id == SysRole.role_id)
        .where(SysUserRole.user_id == user_id, SysRole.status == "0", SysRole.del_flag == "0")
    )
    return result.scalars().all()


async def get_child_dept_ids(db: AsyncSession, dept_id: int) -> list[int]:
    """递归获取某部门及其所有下级部门 ID(基于 ancestors 字段)"""
    if dept_id is None or dept_id == 0:
        return []
    result = await db.execute(select(SysDept.dept_id, SysDept.ancestors).where(SysDept.del_flag == "0"))
    ids: list[int] = []
    for did, ancestors in result.all():
        anc = (ancestors or "").strip()
        # 自己的 ancestors 形如 "0,100,101",检查 dept_id 是否在其中
        if did == dept_id or (anc and f",{dept_id}," in f",{anc},") or anc.startswith(f"{dept_id},") or anc == str(dept_id) or anc.endswith(f",{dept_id}"):
            ids.append(did)
    return ids


async def get_custom_dept_ids(db: AsyncSession, role_ids: list[int]) -> list[int]:
    """data_scope=2 时,根据角色绑定的部门取并集"""
    if not role_ids:
        return []
    result = await db.execute(
        select(SysRoleDept.dept_id).where(SysRoleDept.role_id.in_(role_ids)).distinct()
    )
    return [row[0] for row in result.all()]


async def apply_data_scope(
    db: AsyncSession,
    current_user: SysUser,
    query: Select,
    dept_col: ColumnElement | None = None,
    user_id_col: ColumnElement | None = None,
) -> Select:
    """根据当前用户角色,给查询加上数据权限过滤

    参数:
        db: 异步 session
        current_user: 当前登录用户
        query: 基础查询
        dept_col: 目标表上代表「部门ID」的列(可选,用于 scope 2/3/4)
        user_id_col: 目标表上代表「用户ID」的列(可选,用于 scope 5)

    规则:
        - 超级管理员 (user_id == 1) 不加过滤
        - 取所有角色中 data_scope 数字最小者(1=最宽松,5=最严)
        - 多个角色取「并集」(若依的策略:任一角色允许即放行)
    """
    # 1. 超管
    if current_user.user_id == 1:
        return query

    # 2. 取用户所有角色
    roles = await get_user_roles(db, current_user.user_id)
    if not roles:
        # 没有任何角色 → 啥都看不到(scope=5 兜底)
        if user_id_col is not None:
            return query.where(user_id_col == current_user.user_id)
        return query.where(False)  # noqa: PGV002  # 一定为空集

    # 3. 收集所有 scope
    scopes = {r.data_scope for r in roles}

    # 若任意角色 data_scope=1,直接放行
    if DATA_SCOPE_ALL in scopes:
        return query

    # 取所有 data_scope=2 的角色对应的部门并集
    custom_dept_ids: set[int] = set()
    if DATA_SCOPE_CUSTOM in scopes:
        custom_role_ids = [r.role_id for r in roles if r.data_scope == DATA_SCOPE_CUSTOM]
        for did in await get_custom_dept_ids(db, custom_role_ids):
            custom_dept_ids.add(did)

    # 取本部门及以下(只要有角色是 4,或自己是 4)
    dept_subtree_ids: set[int] = set()
    if DATA_SCOPE_DEPT_AND_CHILD in scopes and current_user.dept_id:
        for did in await get_child_dept_ids(db, current_user.dept_id):
            dept_subtree_ids.add(did)

    # 本部门
    own_dept_ids: set[int] = set()
    if DATA_SCOPE_DEPT in scopes and current_user.dept_id:
        own_dept_ids.add(current_user.dept_id)

    # 仅本人
    self_ids: set[int] = {current_user.user_id}

    # 合并:任一角色允许即可(并集)
    allowed_dept_ids: set[int] = set()
    if DATA_SCOPE_DEPT_AND_CHILD in scopes:
        allowed_dept_ids |= dept_subtree_ids
    if DATA_SCOPE_DEPT in scopes:
        allowed_dept_ids |= own_dept_ids
    if DATA_SCOPE_CUSTOM in scopes:
        allowed_dept_ids |= custom_dept_ids

    # 没有 dept_col 但又需要按部门过滤 → 强制按本人(scope=5 兜底)
    if dept_col is None and allowed_dept_ids:
        if user_id_col is not None:
            return query.where(user_id_col == current_user.user_id)
        return query.where(False)

    # 构造过滤条件
    if user_id_col is not None and allowed_dept_ids:
        # 同时按 dept_id 和 user_id
        return query.where(
            (dept_col.in_(allowed_dept_ids)) | (user_id_col == current_user.user_id)
            if dept_col is not None
            else user_id_col == current_user.user_id
        )
    if user_id_col is not None and not allowed_dept_ids:
        return query.where(user_id_col == current_user.user_id)
    if dept_col is not None and allowed_dept_ids:
        return query.where(dept_col.in_(allowed_dept_ids))

    # 兜底:仅本人
    if user_id_col is not None:
        return query.where(user_id_col == current_user.user_id)
    return query.where(False)


__all__ = [
    "DATA_SCOPE_ALL",
    "DATA_SCOPE_CUSTOM",
    "DATA_SCOPE_DEPT",
    "DATA_SCOPE_DEPT_AND_CHILD",
    "DATA_SCOPE_SELF",
    "get_user_roles",
    "get_child_dept_ids",
    "get_custom_dept_ids",
    "apply_data_scope",
]
