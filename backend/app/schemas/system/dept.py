"""部门管理 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DeptBase(BaseModel):
    parent_id: int = 0
    dept_name: str = Field(min_length=1, max_length=30)
    order_num: int = 0
    leader: Optional[str] = ""
    phone: Optional[str] = ""
    email: Optional[str] = ""
    status: str = "0"


class DeptCreate(DeptBase):
    pass


class DeptUpdate(BaseModel):
    parent_id: Optional[int] = None
    dept_name: Optional[str] = None
    order_num: Optional[int] = None
    leader: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    status: Optional[str] = None


class DeptOut(DeptBase):
    dept_id: int
    ancestors: Optional[str] = ""
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DeptTreeNode(DeptOut):
    children: list["DeptTreeNode"] = Field(default_factory=list)


DeptTreeNode.model_rebuild()


class DeptQuery(BaseModel):
    dept_name: Optional[str] = None
    status: Optional[str] = None


__all__ = [
    "DeptBase",
    "DeptCreate",
    "DeptUpdate",
    "DeptOut",
    "DeptTreeNode",
    "DeptQuery",
]
