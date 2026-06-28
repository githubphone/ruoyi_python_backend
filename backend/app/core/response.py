"""统一响应封装 — 对齐若依的 {code, msg, data} 格式

若依规范:
- 200: 成功
- 401: 未登录/token 过期
- 403: 无权限
- 404: 资源不存在
- 500: 服务器错误
- 1001: 业务异常
- 1002: 数据校验失败
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseModel(BaseModel, Generic[T]):
    """统一响应体"""

    code: int = Field(default=200, description="状态码")
    msg: str = Field(default="操作成功", description="消息")
    data: T | None = Field(default=None, description="数据")

    model_config = {"json_schema_extra": {"example": {"code": 200, "msg": "操作成功", "data": {}}}}


class PageResponse(BaseModel, Generic[T]):
    """分页响应"""

    total: int = Field(description="总记录数")
    rows: list[T] = Field(default_factory=list, description="数据列表")
    page_num: int = Field(default=1, description="当前页")
    page_size: int = Field(default=10, description="每页大小")


# 若依状态码
class Code:
    SUCCESS = 200
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    SERVER_ERROR = 500
    BUSINESS_ERROR = 1001
    VALIDATION_ERROR = 1002


def R(
    code: int = Code.SUCCESS,
    msg: str = "操作成功",
    data: Any = None,
) -> dict[str, Any]:
    """构造统一响应字典"""
    return {"code": code, "msg": msg, "data": data}


def success(data: Any = None, msg: str = "操作成功") -> dict[str, Any]:
    return R(Code.SUCCESS, msg, data)


def fail(code: int = Code.BUSINESS_ERROR, msg: str = "操作失败", data: Any = None) -> dict[str, Any]:
    return R(code, msg, data)