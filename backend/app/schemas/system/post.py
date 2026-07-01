"""岗位管理 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PostBase(BaseModel):
    post_code: str = Field(min_length=1, max_length=64)
    post_name: str = Field(min_length=1, max_length=50)
    post_sort: int = 0
    status: str = "0"
    remark: Optional[str] = ""


class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    post_code: Optional[str] = None
    post_name: Optional[str] = None
    post_sort: Optional[int] = None
    status: Optional[str] = None
    remark: Optional[str] = None


class PostOut(PostBase):
    post_id: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PostQuery(BaseModel):
    post_code: Optional[str] = None
    post_name: Optional[str] = None
    status: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


__all__ = ["PostBase", "PostCreate", "PostUpdate", "PostOut", "PostQuery"]
