"""Pydantic Schema - 登录认证相关"""

from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求"""

    username: str = Field(min_length=1, max_length=30, description="用户名")
    password: str = Field(min_length=1, max_length=100, description="密码")
    code: str | None = Field(default=None, description="验证码")
    uuid: str | None = Field(default=None, description="验证码标识")


class LoginResponse(BaseModel):
    """登录成功响应"""

    token: str = Field(description="JWT token")


class CaptchaResponse(BaseModel):
    """验证码响应"""

    captcha_enabled: bool = Field(description="是否启用验证码")
    img: str = Field(description="base64 编码的验证码图片")
    uuid: str = Field(description="验证码唯一标识")


class UserInfo(BaseModel):
    """当前登录用户信息"""

    user_id: int
    user_name: str
    nick_name: str
    email: str | None = ""
    phonenumber: str | None = ""
    avatar: str | None = ""
    sex: str | None = "0"
    dept_id: int | None = None
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)