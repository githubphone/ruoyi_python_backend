"""pytest 全局 fixture

策略:
- 每个 test function 都重新创建 client / redis(避免 loop closed)
- admin_token: 每个 test 重新登录
- 不 flushdb(避免影响 uvicorn 正在用的数据),只清 login 相关 keys
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import pytest_asyncio
import redis.asyncio as aioredis

BASE = "http://127.0.0.1:8000"
API = f"{BASE}/api/v1"


def _load_env() -> dict[str, str]:
    env = {}
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


@pytest.fixture(scope="session")
def env_config() -> dict[str, str]:
    return _load_env()


@pytest_asyncio.fixture
async def redis_client(env_config):
    """每个 test 重新创建 Redis 连接"""
    r = aioredis.from_url(env_config["REDIS_URL"], decode_responses=True)
    yield r
    await r.aclose()


@pytest_asyncio.fixture
async def clean_redis_login(env_config):
    """每个 test 前清登录相关的 keys(login:lock:*, login:err:*)"""
    r = aioredis.from_url(env_config["REDIS_URL"], decode_responses=True)
    keys = []
    async for key in r.scan_iter("login:*"):
        keys.append(key)
    if keys:
        await r.delete(*keys)
    yield
    await r.aclose()


@pytest_asyncio.fixture
async def client(clean_redis_login):
    """异步 HTTP 客户端"""
    async with httpx.AsyncClient(base_url=BASE, timeout=10) as c:
        yield c


@pytest_asyncio.fixture
async def admin_token(client, redis_client):
    """登录 admin 拿 token"""
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")
    assert code, "captcha code not in redis"

    r = await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "admin123", "code": code, "uuid": cap["uuid"]},
    )
    body = r.json()
    assert body["code"] == 200, f"login failed: {body}"
    return body["data"]["token"]


@pytest_asyncio.fixture
async def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}