"""认证 API:登录 / 登出 / 获取用户信息 / 验证码"""

from __future__ import annotations

import uuid
from datetime import datetime

from captcha.image import ImageCaptcha
from fastapi import APIRouter, Depends, Request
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
from app.models.system.user import SysUser
from app.redis_client import RedisKeys, get_redis
from app.schemas.system.auth import (
    CaptchaResponse,
    LoginRequest,
    LoginResponse,
    UserInfo,
)
from app.services.audit import record_login_log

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
    import io

    img_base64 = base64.b64encode(img_bytes.getvalue()).decode()

    cap_uuid = uuid.uuid4().hex
    key = RedisKeys.CAPTCHA.format(uuid=cap_uuid)
    await redis.setex(key, settings.CAPTCHA_EXPIRE, code)

    return R(
        data=CaptchaResponse(
            captcha_enabled=True,
            img=f"data:image/png;base64,{img_base64}",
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

    # 5. 签发 JWT
    token = create_access_token(
        user_id=user.user_id,
        dept_id=user.dept_id,
        roles=["admin"] if user.user_id == 1 else ["common"],
        permissions=["*"] if user.user_id == 1 else [],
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


# ==================== 登出 ====================
@router.post("/logout", summary="登出")
@Log(title="用户登出", business_type=BusinessType.FORCE)
async def logout(user: CurrentUser) -> dict:
    return R(msg="退出成功")


# ==================== 获取用户信息 ====================
@router.get("/getInfo", summary="获取当前用户信息")
async def get_info(user: CurrentUser) -> dict:
    is_admin = user.user_id == 1
    roles = ["admin"] if is_admin else ["common"]
    permissions = ["*:*:*"] if is_admin else []

    info = UserInfo(
        user_id=user.user_id,
        user_name=user.user_name,
        nick_name=user.nick_name,
        email=user.email or "",
        phonenumber=user.phonenumber or "",
        avatar=user.avatar or "",
        sex=user.sex or "0",
        dept_id=user.dept_id,
        roles=roles,
        permissions=permissions,
    )

    return R(
        data={
            "user": info.model_dump(),
            "roles": roles,
            "permissions": permissions,
        }
    )