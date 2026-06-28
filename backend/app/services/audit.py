"""审计日志服务

提供:
- record_login_log: 记录登录日志(成功/失败)
- record_oper_log: 记录操作日志(异步落库)

设计要点:
- 异步落库:用 asyncio.create_task,失败只 loguru warning,不阻塞主请求
- 失败容错:任何异常都被捕获,绝不传播到主流程
"""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime
from typing import Any

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.system.login_log import SysLoginLog
from app.models.system.oper_log import SysOperLog


def _safe_truncate(value: str | None, max_len: int = 2000) -> str:
    """截断超长字段"""
    if not value:
        return ""
    return value if len(value) <= max_len else value[:max_len] + "...(truncated)"


# ============================================
# 登录日志
# ============================================
async def record_login_log(
    user_name: str,
    status: str,  # "0" 成功, "1" 失败
    ipaddr: str = "",
    msg: str = "",
) -> None:
    """记录登录日志(异步,失败不抛异常)"""
    try:
        async with AsyncSessionLocal() as session:
            log = SysLoginLog(
                user_name=user_name,
                ipaddr=ipaddr,
                status=status,
                msg=msg[:255] if msg else "",
                login_time=datetime.now(),
            )
            session.add(log)
            await session.commit()
    except Exception as e:
        logger.warning(f"[audit] record_login_log failed: {e}")


# ============================================
# 操作日志
# ============================================
async def record_oper_log(
    title: str = "",
    business_type: str = "0",
    method: str = "",
    request_method: str = "",
    oper_name: str = "",
    oper_url: str = "",
    oper_ip: str = "",
    oper_param: Any = None,
    json_result: Any = None,
    status: str = "0",
    error_msg: str = "",
    cost_time: int = 0,
) -> None:
    """记录操作日志(异步,失败不抛异常)"""
    try:
        param_str = json.dumps(oper_param, ensure_ascii=False, default=str) if oper_param else ""
        result_str = json.dumps(json_result, ensure_ascii=False, default=str) if json_result else ""

        async with AsyncSessionLocal() as session:
            log = SysOperLog(
                title=title,
                business_type=business_type,
                method=method,
                request_method=request_method,
                oper_name=oper_name,
                oper_url=oper_url[:255] if oper_url else "",
                oper_ip=oper_ip[:128] if oper_ip else "",
                oper_param=_safe_truncate(param_str, 2000),
                json_result=_safe_truncate(result_str, 2000),
                status=status,
                error_msg=error_msg[:2000] if error_msg else "",
                oper_time=datetime.now(),
                cost_time=cost_time,
            )
            session.add(log)
            await session.commit()
    except Exception as e:
        logger.warning(f"[audit] record_oper_log failed: {e}")


def record_oper_log_async(
    title: str = "",
    business_type: str = "0",
    request_method: str = "",
    oper_name: str = "",
    oper_url: str = "",
    oper_ip: str = "",
    oper_param: Any = None,
    json_result: Any = None,
    status: str = "0",
    error_msg: str = "",
    cost_time: int = 0,
    method: str = "",
) -> None:
    """fire-and-forget 异步记录操作日志(不阻塞主请求)"""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(
            record_oper_log(
                title=title,
                business_type=business_type,
                method=method,
                request_method=request_method,
                oper_name=oper_name,
                oper_url=oper_url,
                oper_ip=oper_ip,
                oper_param=oper_param,
                json_result=json_result,
                status=status,
                error_msg=error_msg,
                cost_time=cost_time,
            )
        )
    except RuntimeError:
        # 没有 running loop(单元测试场景),降级同步落库
        asyncio.run(
            record_oper_log(
                title=title,
                business_type=business_type,
                method=method,
                request_method=request_method,
                oper_name=oper_name,
                oper_url=oper_url,
                oper_ip=oper_ip,
                oper_param=oper_param,
                json_result=json_result,
                status=status,
                error_msg=error_msg,
                cost_time=cost_time,
            )
        )


# ============================================
# 装饰器支持
# ============================================
class OperLogContext:
    """操作日志上下文(装饰器用)"""

    def __init__(
        self,
        title: str,
        business_type: str = "0",
    ):
        self.title = title
        self.business_type = business_type
        self.start_time = 0.0