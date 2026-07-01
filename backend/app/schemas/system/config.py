"""参数配置 Schema"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ConfigBase(BaseModel):
    config_name: str = Field(min_length=1, max_length=100, description="参数名称")
    config_key: str = Field(min_length=1, max_length=100, description="参数键名")
    config_value: Optional[str] = ""
    config_type: str = Field(default="N", description="系统内置(Y是 N否)")
    remark: Optional[str] = ""


class ConfigCreate(ConfigBase):
    pass


class ConfigUpdate(BaseModel):
    config_name: Optional[str] = None
    config_key: Optional[str] = None
    config_value: Optional[str] = None
    config_type: Optional[str] = None
    remark: Optional[str] = None


class ConfigOut(ConfigBase):
    config_id: int
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ConfigQuery(BaseModel):
    config_name: Optional[str] = None
    config_key: Optional[str] = None
    config_type: Optional[str] = None
    page_num: int = 1
    page_size: int = Field(default=10, ge=1, le=100)


__all__ = ["ConfigCreate", "ConfigUpdate", "ConfigOut", "ConfigQuery"]