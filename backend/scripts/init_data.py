"""初始化数据:创建 admin 用户(若依默认)"""

from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy import select

from app.config import settings
from app.core.security import hash_password
from app.database import db_session, init_db
from app.models.system.user import SysUser


async def init_admin() -> None:
    """创建 admin 用户(若依默认 user_id=1)"""
    await init_db()

    async with db_session() as session:
        # 检查是否已有 admin
        result = await session.execute(select(SysUser).where(SysUser.user_name == "admin"))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"[init] admin 已存在 (user_id={existing.user_id})")
            return

        # 若依默认密码:admin123
        admin = SysUser(
            user_name="admin",
            nick_name="超级管理员",
            password=hash_password("admin123"),
            email="admin@ruoyi.local",
            phonenumber="15888888888",
            sex="0",
            status="0",
            user_type="00",
            remark="系统内置超级管理员",
            create_time=datetime.now(),
            update_time=datetime.now(),
        )
        session.add(admin)
        await session.flush()
        print(f"[init] 创建 admin 成功 (user_id={admin.user_id})")

    print(f"\n[init] 数据库: {settings.DATABASE_URL.split('@')[-1]}")
    print(f"[init] 默认账号: admin / admin123")
    print(f"[init] 若要修改密码,请登录后到 '个人信息' 页面")


if __name__ == "__main__":
    asyncio.run(init_admin())