"""JWT + 密码哈希(若依风格)

若依默认:
- bcrypt 哈希,盐值自动
- JWT HS256,claims 包含 {user_id, dept_id, roles, permissions, exp}
- 过期时间默认 720 分钟(12 小时)
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings
from app.core.exceptions import UnauthorizedException

# bcrypt 配置(若依默认 rounds=10,我们用 12 更安全一点)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=settings.BCRYPT_ROUNDS)


def hash_password(plain: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """校验密码"""
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


def create_access_token(
    user_id: int,
    dept_id: int | None = None,
    roles: list[str] | None = None,
    permissions: list[str] | None = None,
    expire_minutes: int | None = None,
    jti: str | None = None,
) -> str:
    """签发 JWT

    jti (JWT ID): 每个会话唯一,用于:
    - 多端登录互不干扰(同一用户不同浏览器/手机)
    - 单端强退(只干掉指定 token,不误伤其他端)
    """
    if expire_minutes is None:
        expire_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES

    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "user_id": user_id,
        "dept_id": dept_id,
        "roles": roles or [],
        "permissions": permissions or [],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expire_minutes)).timestamp()),
        "jti": jti or uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """解析 JWT,失败抛 UnauthorizedException"""
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as e:
        raise UnauthorizedException(f"无效的令牌: {e}") from e