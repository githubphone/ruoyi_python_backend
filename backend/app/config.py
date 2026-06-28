"""应用配置 - pydantic-settings 自动读取 .env"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ============ 应用基础 ============
    APP_NAME: str = "RuoYi-Python"
    APP_ENV: str = "dev"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_VERSION: str = "1.0.0"
    APP_TIMEZONE: str = "Asia/Shanghai"

    # ============ 数据库 ============
    DATABASE_URL: str = "mysql+aiomysql://ruoyi:ruoyi@123@127.0.0.1:3306/ruoyi_python"
    DATABASE_ECHO: bool = False
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_RECYCLE: int = 3600

    # ============ Redis ============
    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    REDIS_MAX_CONNECTIONS: int = 50

    # ============ JWT ============
    JWT_SECRET_KEY: str = "change-me-please"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 720  # 12 小时

    # ============ 密码 ============
    BCRYPT_ROUNDS: int = 12

    # ============ 登录安全 ============
    LOGIN_MAX_RETRY_COUNT: int = 5
    LOGIN_LOCK_DURATION: int = 10  # 分钟
    CAPTCHA_ENABLED: bool = True

    # ============ CORS ============
    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["*"])

    # ============ 日志 ============
    LOG_LEVEL: str = "INFO"
    LOG_PATH: str = "./logs"
    LOG_RETENTION_DAYS: int = 30

    # ============ 文件上传 ============
    UPLOAD_DIR: str = "./uploads"
    UPLOAD_MAX_SIZE_MB: int = 50

    # ============ 定时任务 ============
    SCHEDULER_ENABLED: bool = False

    # ============ 缓存 ============
    DICT_CACHE_EXPIRE: int = 3600
    CONFIG_CACHE_EXPIRE: int = 3600
    CAPTCHA_EXPIRE: int = 300

    # ============ Swagger ============
    SWAGGER_ENABLED: bool = True
    SWAGGER_PATH: str = "/docs"
    REDOC_PATH: str = "/redoc"

    @property
    def BASE_DIR(self) -> Path:
        return Path(__file__).resolve().parent.parent


settings = Settings()

# 路径转绝对路径
settings.LOG_PATH = str(settings.BASE_DIR / "logs")
settings.UPLOAD_DIR = str(settings.BASE_DIR / "uploads")