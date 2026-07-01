"""通用 Schema"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RModel(BaseModel):
    """统一响应(给前端用)"""

    code: int = 200
    msg: str = "操作成功"
    data: Any = None


class IdResponse(BaseModel):
    """新增/删除后返回的 ID 列表"""

    ids: list[int] = Field(default_factory=list)


class BatchIds(BaseModel):
    """批量操作请求体"""

    ids: list[int] = Field(..., min_length=1, description="主键 ID 列表")


__all__ = ["RModel", "IdResponse", "BatchIds"]
