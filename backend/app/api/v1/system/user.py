"""用户管理 API"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.decorators import BusinessType, Log
from app.core.exceptions import BusinessException
from app.core.response import R
from app.crud.system.user import user_crud
from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.system.user import (
    UserAssignRoles,
    UserChangeStatus,
    UserCreate,
    UserQuery,
    UserResetPwd,
    UserUpdate,
)
from app.services.system.user import user_service

router = APIRouter(prefix="/system/user", tags=["系统管理 - 用户"])


@router.get("/list", summary="用户列表")
async def list_users(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = None,  # type: ignore
    user_name: str | None = Query(None),
    phonenumber: str | None = Query(None),
    status: str | None = Query(None),
    dept_id: int | None = Query(None),
    page_num: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    q = UserQuery(
        user_name=user_name,
        phonenumber=phonenumber,
        status=status,
        dept_id=dept_id,
        page_num=page_num,
        page_size=page_size,
    )
    total, rows = await user_crud.list_paged_with_scope(db, current_user=user, q=q)
    # 关联部门名
    dept_ids = list({r.dept_id for r in rows if r.dept_id})
    dept_map: dict[int, str] = {}
    if dept_ids:
        from sqlalchemy import select
        from app.models.system.dept import SysDept

        rs = (await db.execute(select(SysDept.dept_id, SysDept.dept_name).where(SysDept.dept_id.in_(dept_ids)))).all()
        dept_map = {r[0]: r[1] for r in rs}
    items = []
    for r in rows:
        items.append(
            {
                "user_id": r.user_id,
                "user_name": r.user_name,
                "nick_name": r.nick_name,
                "email": r.email or "",
                "phonenumber": r.phonenumber or "",
                "sex": r.sex or "0",
                "avatar": r.avatar or "",
                "status": r.status,
                "dept_id": r.dept_id,
                "dept_name": dept_map.get(r.dept_id, "") if r.dept_id else "",
                "login_ip": r.login_ip or "",
                "login_date": r.login_date.isoformat() if r.login_date else None,
                "create_time": r.create_time.isoformat() if r.create_time else None,
                "admin": r.user_id == 1,
            }
        )
    return R(data={"total": total, "rows": items, "page_num": page_num, "page_size": page_size})


@router.get("/detail/{user_id}", summary="用户详情")
async def get_user_detail(user_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    detail = await user_crud.get_detail(db, user_id)
    if detail is None:
        raise BusinessException("用户不存在")
    u = detail["user"]
    return R(
        data={
            "user_id": u.user_id,
            "user_name": u.user_name,
            "nick_name": u.nick_name,
            "email": u.email or "",
            "phonenumber": u.phonenumber or "",
            "sex": u.sex or "0",
            "avatar": u.avatar or "",
            "status": u.status,
            "dept_id": u.dept_id,
            "dept_name": detail["dept_name"],
            "role_ids": detail["role_ids"],
            "post_ids": detail["post_ids"],
            "remark": u.remark or "",
            "admin": u.user_id == 1,
        }
    )


@router.post("", summary="新增用户")
@Log(title="用户管理", business_type=BusinessType.INSERT)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    u = await user_service.create(db, payload)
    return R(data={"user_id": u.user_id}, msg="新增成功")


@router.put("", summary="修改用户")
@Log(title="用户管理", business_type=BusinessType.UPDATE)
async def update_user(payload: UserUpdate, user_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await user_service.update(db, user_id, payload)
    return R(msg="修改成功")


@router.delete("/{user_ids}", summary="删除用户")
@Log(title="用户管理", business_type=BusinessType.DELETE)
async def delete_users(user_ids: str, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    ids = [int(x) for x in user_ids.split(",") if x.strip()]
    for uid in ids:
        await user_service.delete(db, uid)
    return R(msg=f"删除 {len(ids)} 个用户")


@router.put("/resetPwd", summary="重置密码")
@Log(title="用户管理", business_type=BusinessType.UPDATE)
async def reset_pwd(payload: UserResetPwd, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await user_service.reset_password(db, payload.user_id, payload.password)
    return R(msg="重置成功")


@router.put("/changeStatus", summary="修改用户状态")
@Log(title="用户管理", business_type=BusinessType.UPDATE)
async def change_status(payload: UserChangeStatus, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await user_service.change_status(db, payload.user_id, payload.status)
    return R(msg="状态修改成功")


@router.put("/assignRoles", summary="分配角色")
@Log(title="用户管理", business_type=BusinessType.GRANT)
async def assign_roles(payload: UserAssignRoles, db: AsyncSession = Depends(get_db), user: CurrentUser = None) -> dict:  # type: ignore
    await user_service.assign_roles(db, payload.user_id, payload.role_ids)
    return R(msg="分配成功")
