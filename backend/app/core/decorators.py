"""装饰器集合

- @Log(title, business_type): 自动记录操作日志
- @RepeatSubmit(interval): 防重复提交(Redis)
"""

from __future__ import annotations

import functools
import inspect
import json
from datetime import datetime
from typing import Callable

from fastapi import Request

from app.core.exceptions import BusinessException
from app.services.audit import record_oper_log_async


# ============================================
# 业务类型常量(对齐若依)
# ============================================
class BusinessType:
    OTHER = "0"
    INSERT = "1"
    UPDATE = "2"
    DELETE = "3"
    GRANT = "4"  # 授权
    EXPORT = "5"
    IMPORT = "6"
    FORCE = "7"  # 强退
    GENCODE = "8"
    CLEAN = "9"


# ============================================
# @Log 装饰器 — 自动记录操作日志
# ============================================
def Log(title: str, business_type: str = BusinessType.OTHER) -> Callable:
    """操作日志装饰器

    用法:
        @router.post("/user")
        @Log(title="用户管理", business_type=BusinessType.INSERT)
        async def create_user(...): ...

    自动从 Request 提取 IP / 操作人(从函数参数或 kwargs 找 CurrentUser 类型),
    调用结束后异步落库。
    """

    def decorator(func: Callable) -> Callable:
        sig = inspect.signature(func)
        # 找函数里所有 type 是 SysUser 或带 CurrentUser 注解的参数
        user_param_names = [
            name
            for name, p in sig.parameters.items()
            if p.annotation is not None
            and (
                getattr(p.annotation, "__name__", "") in ("SysUser", "CurrentUser")
                or "CurrentUser" in str(p.annotation)
                or "SysUser" in str(p.annotation)
            )
        ]

        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start = datetime.now()
            # 找到 request 对象
            request: Request | None = None
            for v in list(args) + list(kwargs.values()):
                if isinstance(v, Request):
                    request = v
                    break

            # 操作人(从 kwargs / args 取,按注解名匹配)
            oper_name = ""
            for name in user_param_names:
                user = kwargs.get(name)
                if user is None and args:
                    # 按位置匹配
                    param_list = list(sig.parameters.keys())
                    if name in param_list:
                        idx = param_list.index(name)
                        if idx < len(args):
                            user = args[idx]
                if user is not None:
                    oper_name = getattr(user, "user_name", "") or getattr(user, "username", "")
                    if oper_name:
                        break

            oper_ip = request.client.host if request and request.client else ""
            oper_url = str(request.url.path) if request else ""
            method = f"{func.__module__}.{func.__name__}"

            status = "0"
            error_msg = ""
            result = None

            try:
                result = await func(*args, **kwargs)
                return result
            except BusinessException as e:
                status = "1"
                error_msg = e.msg
                raise
            except Exception as e:
                status = "1"
                error_msg = str(e)
                raise
            finally:
                cost_ms = int((datetime.now() - start).total_seconds() * 1000)
                record_oper_log_async(
                    title=title,
                    business_type=business_type,
                    method=method,
                    request_method=(request.method if request else ""),
                    oper_name=oper_name,
                    oper_url=oper_url,
                    oper_ip=oper_ip,
                    oper_param=_safe_params(args, kwargs, func),
                    json_result=_safe_result(result) if status == "0" else None,
                    status=status,
                    error_msg=error_msg,
                    cost_time=cost_ms,
                )

        return wrapper

    return decorator


def _safe_params(args, kwargs, func) -> dict:
    """提取请求参数(转 dict,排除 Request/DB session/非 Pydantic 对象)"""
    sig = inspect.signature(func)
    params = list(sig.parameters.values())
    out = {}

    # 把 args 按位置映射到参数名
    bound = dict(zip([p for p in params], args))
    # 加上 kwargs
    for k, v in kwargs.items():
        bound[k] = v

    for name, val in bound.items():
        if isinstance(val, (Request,)):
            continue
        # 跳过带 Depends 注解的
        ann = params[bound_name_index(params, name)].annotation if bound_name_index(params, name) is not None else None
        if name in ("db", "redis", "user", "current_user"):
            continue
        try:
            if hasattr(val, "model_dump"):
                out[name] = val.model_dump()
            elif isinstance(val, (str, int, float, bool, list, dict)):
                out[name] = val
        except Exception:
            pass
    return out


def bound_name_index(params, name):
    for i, p in enumerate(params):
        if p.name == name:
            return i
    return None


def _safe_result(value) -> dict | None:
    """提取返回值(转 dict)"""
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump()
        except Exception:
            return None
    return None


# ============================================
# @RepeatSubmit 防重复提交装饰器
# ============================================
def RepeatSubmit(interval: int = 5) -> Callable:
    """防重复提交装饰器(Redis 实现)

    同一用户 + 同一方法 + interval 秒内重复请求,抛出异常。
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # 找到当前用户和 redis
            user = kwargs.get("user") or kwargs.get("current_user")
            redis = kwargs.get("redis")
            request: Request | None = None
            for v in list(args) + list(kwargs.values()):
                if isinstance(v, Request):
                    request = v
                    break

            if user is None or redis is None or request is None:
                # 缺少依赖,跳过检查
                return await func(*args, **kwargs)

            user_id = getattr(user, "user_id", "anon")
            key = f"repeat:{user_id}:{func.__name__}"
            if await redis.get(key):
                raise BusinessException("请勿重复提交")
            await redis.setex(key, interval, "1")
            return await func(*args, **kwargs)

        return wrapper

    return decorator