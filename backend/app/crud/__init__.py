"""通用 CRUD 基类(分页 + 软删 + 数据权限)

提供:
- get / list / create / update / delete / batch_delete
- list_paged: 分页 + 数据权限过滤
- 软删除(del_flag = '2')

所有具体表的 CRUD 都继承自 CRUDBase,只需声明 model 和主键字段。
"""
from __future__ import annotations

from typing import Any, Generic, Sequence, Type, TypeVar

from pydantic import BaseModel
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

ModelType = TypeVar("ModelType", bound=DeclarativeBase)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """CRUD 基类

    用法:
        class CRUDUser(CRUDBase[SysUser, UserCreate, UserUpdate]):
            pass

        user_crud = CRUDUser(SysUser)
    """

    def __init__(self, model: Type[ModelType]) -> None:
        self.model = model

    async def get(self, db: AsyncSession, pk: Any) -> ModelType | None:
        """按主键查一条"""
        result = await db.execute(select(self.model).where(self.model.del_flag == "0") if hasattr(self.model, "del_flag") else select(self.model))
        return result.scalars().first()

    async def get_by_id(self, db: AsyncSession, pk: Any) -> ModelType | None:
        result = await db.execute(select(self.model).where(getattr(self.model, list(self.model.__table__.primary_key.columns)[0].name) == pk))
        return result.scalar_one_or_none()

    async def list_all(self, db: AsyncSession) -> Sequence[ModelType]:
        stmt = select(self.model)
        if hasattr(self.model, "del_flag"):
            stmt = stmt.where(self.model.del_flag == "0")
        result = await db.execute(stmt)
        return result.scalars().all()

    async def list_paged(
        self,
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        filters: list | None = None,
        order_by=None,
    ) -> tuple[int, Sequence[ModelType]]:
        """分页查询

        filters: 额外的 WHERE 条件列表
        order_by: 排序字段或字段列表
        """
        stmt = select(self.model)
        count_stmt = select(func.count()).select_from(self.model)
        if hasattr(self.model, "del_flag"):
            stmt = stmt.where(self.model.del_flag == "0")
            count_stmt = count_stmt.where(self.model.del_flag == "0")
        if filters:
            for f in filters:
                stmt = stmt.where(f)
                count_stmt = count_stmt.where(f)
        if order_by is not None:
            order_by_list = order_by if isinstance(order_by, (list, tuple)) else [order_by]
            stmt = stmt.order_by(*order_by_list)
        total = (await db.execute(count_stmt)).scalar() or 0
        stmt = stmt.offset((page_num - 1) * page_size).limit(page_size)
        rows = (await db.execute(stmt)).scalars().all()
        return total, rows

    async def create(self, db: AsyncSession, obj_in: CreateSchemaType | dict) -> ModelType:
        """创建一条"""
        if isinstance(obj_in, BaseModel):
            data = obj_in.model_dump(exclude_unset=True)
        else:
            data = dict(obj_in)
        obj = self.model(**data)
        db.add(obj)
        await db.commit()
        await db.refresh(obj)
        return obj

    async def update(self, db: AsyncSession, pk: Any, obj_in: UpdateSchemaType | dict) -> ModelType | None:
        """按主键更新"""
        obj = await self.get_by_id(db, pk)
        if obj is None:
            return None
        if isinstance(obj_in, BaseModel):
            data = obj_in.model_dump(exclude_unset=True)
        else:
            data = dict(obj_in)
        for k, v in data.items():
            if hasattr(obj, k):
                setattr(obj, k, v)
        await db.commit()
        await db.refresh(obj)
        return obj

    async def delete(self, db: AsyncSession, pk: Any) -> bool:
        """软删除(del_flag='2')"""
        obj = await self.get_by_id(db, pk)
        if obj is None:
            return False
        if hasattr(obj, "del_flag"):
            obj.del_flag = "2"
            await db.commit()
        else:
            await db.delete(obj)
            await db.commit()
        return True

    async def delete_batch(self, db: AsyncSession, pks: list) -> int:
        """批量软删除"""
        if not pks:
            return 0
        pk_col = list(self.model.__table__.primary_key.columns)[0]
        if hasattr(self.model, "del_flag"):
            result = await db.execute(
                select(self.model).where(pk_col.in_(pks), self.model.del_flag == "0")
            )
            for obj in result.scalars().all():
                obj.del_flag = "2"
            await db.commit()
            return len(pks)
        else:
            await db.execute(delete(self.model).where(pk_col.in_(pks)))
            await db.commit()
            return len(pks)


__all__ = ["CRUDBase"]
