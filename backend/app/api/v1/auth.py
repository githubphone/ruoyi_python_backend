"""认证 API:登录 / 登出 / 获取用户信息 / 验证码"""
from __future__ import annotations

import uuid
from datetime import datetime

from captcha.image import ImageCaptcha
from fastapi import APIRouter, Depends, Header, Request
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import BusinessException, UnauthorizedException
from app.core.response import R
from app.core.security import (
    create_access_token,
    verify_password,
)
from app.core.decorators import Log, BusinessType
from app.database import get_db
from app.dependencies import CurrentUser
from app.models.system.menu import SysMenu
from app.models.system.role import SysRole
from app.models.system.role_menu import SysRoleMenu
from app.models.system.user import SysUser
from app.models.system.user_role import SysUserRole
from app.redis_client import RedisKeys, get_redis
from app.schemas.system.auth import (
    CaptchaResponse,
    LoginRequest,
    LoginResponse,
    UserInfo,
)
from app.services.audit import record_login_log
from app.services.system.online import register_online_user, unregister_online_user
from app.utils.tree import list_to_tree

router = APIRouter(prefix="/auth", tags=["认证"])


# ==================== 验证码 ====================
@router.get("/captchaImage", summary="获取验证码(算术题)")
async def get_captcha_image(redis=Depends(get_redis)) -> dict:
    """若依风格:算术题验证码,例如 '1+2=?@3'"""
    if not settings.CAPTCHA_ENABLED:
        return R(data={"captcha_enabled": False, "img": "", "uuid": ""})

    import random

    a, b = random.randint(1, 9), random.randint(1, 9)
    op = random.choice(["+", "-", "×"])
    if op == "+":
        result = a + b
    elif op == "-":
        a, b = max(a, b), min(a, b)
        result = a - b
    else:
        result = a * b

    text = f"{a} {op} {b} = ?"
    code = str(result)

    image = ImageCaptcha(width=120, height=40)
    img_bytes = image.generate(code)
    import base64

    # 若依 Vue3 前端期望 base64 字符串直接可作 <img src> 用 → 必须带 data URI 前缀
    img_base64 = "data:image/png;base64," + base64.b64encode(img_bytes.getvalue()).decode()

    cap_uuid = uuid.uuid4().hex
    key = RedisKeys.CAPTCHA.format(uuid=cap_uuid)
    await redis.setex(key, settings.CAPTCHA_EXPIRE, code)

    return R(
        data=CaptchaResponse(
            captcha_enabled=True,
            img=img_base64,
            uuid=cap_uuid,
        ).model_dump()
    )


# ==================== 登录 ====================
@router.post("/login", summary="登录")
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
) -> dict:
    client_ip = request.client.host if request.client else ""
    user_agent = request.headers.get("user-agent", "")

    async def fail_and_log(msg: str):
        """登录失败时记录登录日志"""
        await record_login_log(
            user_name=body.username,
            status="1",
            ipaddr=client_ip,
            msg=msg,
        )
        raise BusinessException(msg)

    # 1. 登录限流检查
    lock_key = RedisKeys.LOGIN_LOCK.format(username=body.username)
    if await redis.exists(lock_key):
        ttl = await redis.ttl(lock_key)
        await fail_and_log(f"账号已锁定,请 {ttl} 秒后再试")

    # 2. 验证码校验
    if settings.CAPTCHA_ENABLED:
        if not body.code or not body.uuid:
            await fail_and_log("请输入验证码")
        code_key = RedisKeys.CAPTCHA.format(uuid=body.uuid)
        saved = await redis.get(code_key)
        if not saved:
            await fail_and_log("验证码已过期")
        if saved.lower() != body.code.lower():
            await redis.delete(code_key)
            await _incr_login_error(redis, body.username, lock_key)
            await fail_and_log("验证码错误")
        await redis.delete(code_key)

    # 3. 查询用户
    result = await db.execute(
        select(SysUser).where(SysUser.user_name == body.username, SysUser.del_flag == "0")
    )
    user = result.scalar_one_or_none()
    if user is None:
        await _incr_login_error(redis, body.username, lock_key)
        await fail_and_log("用户名或密码错误")

    if user.status != "0":
        await fail_and_log("账号已停用")

    # 4. 校验密码
    if not verify_password(body.password, user.password):
        await _incr_login_error(redis, body.username, lock_key)
        await fail_and_log("用户名或密码错误")

    # 5. 签发 JWT(角色和权限从 DB 拉)
    role_keys, permissions = await _get_user_role_and_perm(db, user.user_id)
    token = create_access_token(
        user_id=user.user_id,
        dept_id=user.dept_id,
        roles=role_keys,
        permissions=permissions,
    )

    # 6. 更新登录信息
    user.login_ip = client_ip
    user.login_date = datetime.now()
    await db.commit()

    # 7. 清除错误计数
    err_key = RedisKeys.LOGIN_ERROR_COUNT.format(username=body.username)
    await redis.delete(err_key)

    # 8. 记录登录成功日志
    await record_login_log(
        user_name=user.user_name,
        status="0",
        ipaddr=client_ip,
        msg="登录成功",
    )

    # 9. 注册在线会话(强退功能的数据源)
    await register_online_user(redis, token, user, ip=client_ip, user_agent=user_agent)

    logger.info(f"[login] {user.user_name} 登录成功 from {client_ip} ua={user_agent[:50]}")
    return R(data=LoginResponse(token=token).model_dump())


async def _incr_login_error(redis, username: str, lock_key: str) -> None:
    """累计登录错误次数,达到上限则锁定"""
    err_key = RedisKeys.LOGIN_ERROR_COUNT.format(username=username)
    count = await redis.incr(err_key)
    if count == 1:
        await redis.expire(err_key, settings.LOGIN_LOCK_DURATION * 60)
    if count >= settings.LOGIN_MAX_RETRY_COUNT:
        await redis.setex(lock_key, settings.LOGIN_LOCK_DURATION * 60, "1")


async def _get_user_role_and_perm(db: AsyncSession, user_id: int) -> tuple[list[str], list[str]]:
    """取用户角色 key 列表 + 权限字符串列表(去重)
    - 超管(user_id==1)给 ['*:*:*']
    - 否则:从 sys_user_role → sys_role 取 role_key,从 sys_role_menu → sys_menu 取 perms(menu_type='F')
    """
    if user_id == 1:
        return ["admin"], ["*:*:*"]

    role_rows = (
        await db.execute(
            select(SysRole.role_key)
            .join(SysUserRole, SysUserRole.role_id == SysRole.role_id)
            .where(SysUserRole.user_id == user_id, SysRole.status == "0", SysRole.del_flag == "0")
        )
    ).all()
    role_keys = list({r[0] for r in role_rows if r[0]})

    role_ids = [
        r[0]
        for r in (
            await db.execute(
                select(SysUserRole.role_id).where(SysUserRole.user_id == user_id)
            )
        ).all()
    ]
    permissions: set[str] = set()
    if role_ids:
        perm_rows = (
            await db.execute(
                select(SysMenu.perms)
                .join(SysRoleMenu, SysRoleMenu.menu_id == SysMenu.menu_id)
                .where(SysRoleMenu.role_id.in_(role_ids), SysMenu.status == "0", SysMenu.menu_type == "F")
            )
        ).all()
        for r in perm_rows:
            p = (r[0] or "").strip()
            if p:
                permissions.add(p)
    return role_keys, sorted(permissions)


# ==================== 登出 ====================
@router.post("/logout", summary="登出")
@Log(title="用户登出", business_type=BusinessType.FORCE)
async def logout(
    user: CurrentUser,
    authorization: str | None = Header(default=None),
    redis=Depends(get_redis),
) -> dict:
    """登出:清除当前 token 的在线会话"""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
        await unregister_online_user(redis, token)
    return R(msg="退出成功")


# ==================== 获取用户信息 ====================
@router.get("/getInfo", summary="获取当前用户信息")
async def get_info(user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    """返回 {user, roles, permissions}

    注意:user 字段用 camelCase 命名,匹配若依 Vue3 前端 store 的字段名
    (它会校验 user.userId 是否存在,缺了就强制 logout)。
    """
    is_admin = user.user_id == 1
    role_keys, permissions = await _get_user_role_and_perm(db, user.user_id)

    final_roles = role_keys or (["admin"] if is_admin else ["common"])
    final_perms = permissions or (["*:*:*"] if is_admin else [])

    return R(
        data={
            "user": {
                "userId": user.user_id,
                "userName": user.user_name,
                "nickName": user.nick_name,
                "email": user.email or "",
                "phonenumber": user.phonenumber or "",
                "avatar": user.avatar or "",
                "sex": user.sex or "0",
                "deptId": user.dept_id,
                "admin": is_admin,
            },
            "roles": final_roles,
            "permissions": final_perms,
        }
    )


# ==================== 获取菜单路由 ====================
@router.get("/getRouters", summary="获取当前用户菜单路由树")
async def get_routers(user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    """返回前端动态路由树(若依 Vue3 格式)

    - 超管(user_id==1)看所有 status='0' 的菜单
    - 普通用户:取其角色绑定的菜单(M+C 类型,F 按钮不进路由)
    """
    role_rows = (
        await db.execute(
            select(SysUserRole.role_id).where(SysUserRole.user_id == user.user_id)
        )
    ).all()
    role_ids = [r[0] for r in role_rows]

    if user.user_id == 1 or not role_ids:
        # 超管或没有角色 → 看所有启用的菜单
        rows = (
            await db.execute(
                select(SysMenu)
                .where(SysMenu.status == "0")
                .order_by(SysMenu.parent_id.asc(), SysMenu.order_num.asc())
            )
        ).scalars().all()
    else:
        rows = (
            await db.execute(
                select(SysMenu)
                .join(SysRoleMenu, SysRoleMenu.menu_id == SysMenu.menu_id)
                .where(
                    SysRoleMenu.role_id.in_(role_ids),
                    SysMenu.status == "0",
                    SysMenu.menu_type.in_(["M", "C"]),
                )
                .order_by(SysMenu.parent_id.asc(), SysMenu.order_num.asc())
            )
        ).scalars().unique().all()

    # 构造若依 Vue3 路由格式
    flat = []
    for m in rows:
        # Vue Router 4 要求 path 必须以 '/' 开头
        # 但子菜单 (M/C 类型的 children) 的 path 应该是相对路径(不带前导 /),
        # 这样 vue-router 才会把它解析成 parent + child 的形式。
        # 所以只有顶层菜单(parent_id == 0 且非外链)才补前导斜杠。
        raw_path = (m.path or "").strip()
        is_top_level = m.parent_id == 0
        if (
            is_top_level
            and raw_path
            and not raw_path.startswith("/")
            and not _is_external_link(raw_path)
        ):
            route_path = "/" + raw_path
        else:
            # 子菜单保持裸路径(让前端 filterAsyncRouter 拼接到 parent 下)
            # 外链保持原样(permission.js 会用 isHttp 过滤掉,不进 addRoute)
            route_path = raw_path

        flat.append(
            {
                "name": _route_name(m),
                "path": route_path,
                "hidden": m.visible == "1",
                "component": _component(m),
                "query": m.query or "",
                "meta": {
                    "title": m.menu_name,
                    "icon": m.icon or "#",
                    "noCache": m.is_cache == "1",
                    "link": (m.path if m.is_frame == "0" else None),
                },
                "_menu_id": m.menu_id,
                "_parent_id": m.parent_id,
            }
        )

    # 顶层:parent_id=0
    tree = list_to_tree(flat, id_key="_menu_id", parent_key="_parent_id", children_key="children", root_parent_value=0)
    # 清理内部字段
    _clean_tree(tree)
    return R(data=tree)


def _route_name(m: SysMenu) -> str:
    """若依前端用 path 首段大写做路由 name"""
    if m.menu_type == "M":
        return m.path or f"Menu_{m.menu_id}"
    return m.path.replace("/", "_").strip("_").title() or f"Menu_{m.menu_id}"


def _is_external_link(path: str) -> bool:
    """是否为外链 / iframe 内嵌链接 (Vue Router 不应把它当路由 path 处理)"""
    return bool(path) and (
        path.startswith("http://")
        or path.startswith("https://")
        or path.startswith("mailto:")
        or path.startswith("tel:")
    )


def _component(m: SysMenu) -> str:
    if m.menu_type == "M":
        return "Layout"  # 目录用 Layout
    if m.component:
        return m.component
    # 默认:父级 path / 当前 path
    return f"{m.path or ''}/index"


def _clean_tree(nodes: list[dict]) -> None:
    for n in nodes:
        n.pop("_menu_id", None)
        n.pop("_parent_id", None)
        if n.get("children"):
            _clean_tree(n["children"])


# ==================== DEV-ONLY:无验证码登录(仅 APP_ENV=dev) ====================
if settings.APP_ENV == "dev":
    @router.post("/devLogin", summary="[DEV] 无验证码登录(仅开发环境)")
    async def dev_login(
        body: LoginRequest,
        request: Request,
        db: AsyncSession = Depends(get_db),
        redis=Depends(get_redis),
    ) -> dict:
        """仅用于自动化测试(E2E)跳过算术题验证码。生产环境不会注册。"""
        from datetime import datetime

        from sqlalchemy import select

        from app.models.system.user import SysUser

        result = await db.execute(
            select(SysUser).where(
                SysUser.user_name == body.username, SysUser.del_flag == "0"
            )
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise BusinessException("用户名或密码错误")
        if not verify_password(body.password, user.password):
            raise BusinessException("用户名或密码错误")
        if user.status != "0":
            raise BusinessException("账号已停用")

        role_keys, permissions = await _get_user_role_and_perm(db, user.user_id)
        token = create_access_token(
            user_id=user.user_id,
            dept_id=user.dept_id,
            roles=role_keys,
            permissions=permissions,
        )
        user.login_date = datetime.now()
        await db.commit()

        client_ip = request.client.host if request.client else ""
        ua = request.headers.get("user-agent", "")
        await register_online_user(redis, token, user, ip=client_ip, user_agent=ua)

        logger.info(f"[devLogin] {user.user_name} 登录成功 (绕过验证码)")
        return R(data=LoginResponse(token=token).model_dump())
