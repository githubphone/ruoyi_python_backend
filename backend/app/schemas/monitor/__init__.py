"""监控模块 schema"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class OperLogOut(BaseModel):
    """操作日志输出"""

    oper_id: int
    title: Optional[str] = ""
    business_type: Optional[str] = "0"
    method: Optional[str] = ""
    request_method: Optional[str] = ""
    oper_name: Optional[str] = ""
    oper_url: Optional[str] = ""
    oper_ip: Optional[str] = ""
    oper_param: Optional[str] = ""
    json_result: Optional[str] = ""
    status: Optional[str] = "0"
    error_msg: Optional[str] = ""
    oper_time: Optional[datetime] = None
    cost_time: Optional[int] = 0

    model_config = {"from_attributes": True}


class OperLogQuery(BaseModel):
    """操作日志查询条件"""

    title: Optional[str] = None
    oper_name: Optional[str] = None
    business_type: Optional[str] = None
    status: Optional[str] = None
    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class LoginLogOut(BaseModel):
    """登录日志输出"""

    info_id: int
    user_name: Optional[str] = ""
    ipaddr: Optional[str] = ""
    status: Optional[str] = "0"
    msg: Optional[str] = ""
    login_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LoginLogQuery(BaseModel):
    """登录日志查询条件"""

    user_name: Optional[str] = None
    status: Optional[str] = None
    ipaddr: Optional[str] = None
    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class OnlineUserOut(BaseModel):
    """在线用户输出(强退列表项)"""

    tokenId: str = Field(description="会话 token(强退时作为入参)")
    user_id: Optional[int] = None
    user_name: Optional[str] = ""
    nick_name: Optional[str] = ""
    dept_id: Optional[int] = None
    ipaddr: Optional[str] = ""
    login_location: Optional[str] = ""
    browser: Optional[str] = ""
    os: Optional[str] = ""
    login_time: Optional[str] = None


class OnlineUserQuery(BaseModel):
    """在线用户查询条件"""

    ipaddr: Optional[str] = None
    user_name: Optional[str] = None
    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=200)
