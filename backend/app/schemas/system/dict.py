"""字典管理 Schema (dict_type + dict_data)"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ==================== 字典类型 ====================
class DictTypeBase(BaseModel):
    dict_name: str = Field(min_length=1, max_length=100, description="字典名称")
    dict_type: str = Field(min_length=1, max_length=100, description="字典类型(英文唯一)")
    status: str = Field(default="0", description="状态(0正常 1停用)")
    remark: Optional[str] = ""


class DictTypeCreate(DictTypeBase):
    pass


class DictTypeUpdate(BaseModel):
    dict_name: Optional[str] = None
    dict_type: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None


class DictTypeOut(DictTypeBase):
    dict_id: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DictTypeQuery(BaseModel):
    dict_name: Optional[str] = None
    dict_type: Optional[str] = None
    status: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


# ==================== 字典数据 ====================
class DictDataBase(BaseModel):
    dict_sort: int = 0
    dict_label: str = Field(min_length=1, max_length=100, description="字典标签")
    dict_value: str = Field(min_length=1, max_length=100, description="字典键值")
    dict_type: str = Field(min_length=1, max_length=100, description="字典类型")
    css_class: Optional[str] = ""
    list_class: Optional[str] = "default"
    is_default: str = Field(default="N", description="是否默认(Y是 N否)")
    status: str = Field(default="0", description="状态(0正常 1停用)")
    remark: Optional[str] = ""


class DictDataCreate(DictDataBase):
    pass


class DictDataUpdate(BaseModel):
    dict_sort: Optional[int] = None
    dict_label: Optional[str] = None
    dict_value: Optional[str] = None
    dict_type: Optional[str] = None
    css_class: Optional[str] = None
    list_class: Optional[str] = None
    is_default: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None


class DictDataOut(DictDataBase):
    dict_code: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DictDataQuery(BaseModel):
    dict_type: Optional[str] = None
    dict_label: Optional[str] = None
    status: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


__all__ = [
    "DictTypeCreate", "DictTypeUpdate", "DictTypeOut", "DictTypeQuery",
    "DictDataCreate", "DictDataUpdate", "DictDataOut", "DictDataQuery",
]