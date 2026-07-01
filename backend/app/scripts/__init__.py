"""scripts 子包入口(暴露 seed_data 函数)"""
from app.scripts.init_db import seed_data

__all__ = ["seed_data"]
