"""自定义业务异常 + 全局异常处理器"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.response import Code, R


class BusinessException(Exception):
    """业务异常基类"""

    def __init__(self, msg: str = "业务异常", code: int = Code.BUSINESS_ERROR, data=None):
        self.msg = msg
        self.code = code
        self.data = data
        super().__init__(msg)


class UnauthorizedException(BusinessException):
    def __init__(self, msg: str = "认证失败,请重新登录"):
        super().__init__(msg, Code.UNAUTHORIZED)


class ForbiddenException(BusinessException):
    def __init__(self, msg: str = "权限不足"):
        super().__init__(msg, Code.FORBIDDEN)


class NotFoundException(BusinessException):
    def __init__(self, msg: str = "资源不存在"):
        super().__init__(msg, Code.NOT_FOUND)


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器"""

    @app.exception_handler(BusinessException)
    async def business_handler(_: Request, exc: BusinessException) -> JSONResponse:
        return JSONResponse(status_code=200, content=R(exc.code, exc.msg, exc.data))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        # 提取第一条错误信息作为友好提示
        errors = exc.errors()
        msg = errors[0]["msg"] if errors else "参数校验失败"
        return JSONResponse(status_code=200, content=R(Code.VALIDATION_ERROR, f"参数校验失败: {msg}"))

    @app.exception_handler(IntegrityError)
    async def integrity_handler(_: Request, exc: IntegrityError) -> JSONResponse:
        msg = str(exc.orig) if hasattr(exc, "orig") else str(exc)
        # 唯一索引冲突
        if "Duplicate" in msg or "UNIQUE" in msg.upper():
            return JSONResponse(
                status_code=200,
                content=R(Code.BUSINESS_ERROR, "数据已存在,操作失败"),
            )
        return JSONResponse(status_code=200, content=R(Code.SERVER_ERROR, f"数据库错误: {msg}"))

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(status_code=200, content=R(Code.SERVER_ERROR, f"数据库错误: {exc}"))

    @app.exception_handler(Exception)
    async def fallback_handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content=R(Code.SERVER_ERROR, f"服务器内部错误: {exc}"))