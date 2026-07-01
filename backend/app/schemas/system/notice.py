"""通知公告 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class NoticeBase(BaseModel):
    notice_title: str = Field(min_length=1, max_length=200, description="公告标题")
    notice_type: str = Field(default="1", description="公告类型(1通知 2公告)")
    notice_content: Optional[str] = ""
    status: str = Field(default="0", description="状态(0正常 1关闭)")
    remark: Optional[str] = ""


class NoticeCreate(NoticeBase):
    pass


class NoticeUpdate(BaseModel):
    notice_title: Optional[str] = None
    notice_type: Optional[str] = None
    notice_content: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None


class NoticeOut(NoticeBase):
    notice_id: int
    create_by: Optional[str] = ""
    create_time: Optional[datetime] = None
    update_by: Optional[str] = ""
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class NoticeQuery(BaseModel):
    notice_title: Optional[str] = None
    notice_type: Optional[str] = None
    status: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


__all__ = ["NoticeCreate", "NoticeUpdate", "NoticeOut", "NoticeQuery"]