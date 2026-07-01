"""在线用户 + 强退 测试

依赖:
- backend 服务已经跑在 127.0.0.1:8000(uvicorn)
- admin 账号可用
"""
from __future__ import annotations

import pytest
import pytest_asyncio
import redis.asyncio as aioredis

from app.redis_client import RedisKeys

API = "/api/v1"


@pytest_asyncio.fixture(autouse=True)
async def _clean_online_keys(env_config):
    """每个 case 前清 online:user:* 和 jwt:blacklist:* — 避免用例间相互污染"""
    r = aioredis.from_url(env_config["REDIS_URL"], decode_responses=True)
    try:
        for pattern in (RedisKeys.ONLINE_USER.format(token="*"), RedisKeys.JWT_BLACKLIST.format(token="*")):
            keys = []
            async for k in r.scan_iter(match=pattern, count=200):
                keys.append(k)
            if keys:
                await r.delete(*keys)
    finally:
        await r.aclose()
    yield


async def _login(client, redis_client, username: str = "admin", password: str = "admin123") -> str:
    """登录拿 token(支持不同账号)"""
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")
    r = await client.post(
        f"{API}/auth/login",
        json={"username": username, "password": password, "code": code, "uuid": cap["uuid"]},
    )
    body = r.json()
    assert body["code"] == 200, f"login failed: {body}"
    return body["data"]["token"]


async def _count_online(redis_client) -> int:
    n = 0
    async for _ in redis_client.scan_iter(match=RedisKeys.ONLINE_USER.format(token="*"), count=200):
        n += 1
    return n


@pytest.mark.asyncio
async def test_login_creates_online_record(client, redis_client):
    """登录后 Redis 应有 online:user:{token} 记录"""
    token = await _login(client, redis_client, password="admin123")

    key = RedisKeys.ONLINE_USER.format(token=token)
    raw = await redis_client.get(key)
    assert raw, "online record not created"
    import json
    data = json.loads(raw)
    assert data["user_name"] == "admin"
    assert data["tokenId"] == token
    assert data["ipaddr"]  # 应该非空
    assert data["browser"]


@pytest.mark.asyncio
async def test_online_list_returns_record(client, redis_client, auth_headers):
    """在线用户列表应该能查到当前会话"""
    # auth_headers fixture 已经登录过 admin
    r = await client.get(f"{API}/online/list", headers=auth_headers)
    assert r.json()["code"] == 200
    rows = r.json()["data"]["rows"]
    assert len(rows) >= 1
    # 当前用户应该在里面
    names = [row["user_name"] for row in rows]
    assert "admin" in names


@pytest.mark.asyncio
async def test_force_logout_invalidates_token(client, redis_client):
    """强退后,被强退的 token 应该无法访问受保护接口"""
    # 1. 登录拿 token
    token = await _login(client, redis_client, password="admin123")
    headers = {"Authorization": f"Bearer {token}"}

    # 2. 验证 token 现在能用
    r = await client.get(f"{API}/auth/getInfo", headers=headers)
    assert r.json()["code"] == 200

    # 3. 用 token 强退自己(模拟:管理员强退某个用户)
    r = await client.delete(f"{API}/online/{token}", headers=headers)
    assert r.json()["code"] == 200

    # 4. 同一个 token 再次访问,应该 401
    r = await client.get(f"{API}/auth/getInfo", headers=headers)
    assert r.json()["code"] == 401
    assert "失效" in r.json()["msg"] or "请重新登录" in r.json()["msg"]

    # 5. online key 应该被删
    assert await redis_client.get(RedisKeys.ONLINE_USER.format(token=token)) is None
    # 6. blacklist 应该存在
    assert await redis_client.exists(RedisKeys.JWT_BLACKLIST.format(token=token)) == 1


@pytest.mark.asyncio
async def test_force_logout_nonexistent(client, auth_headers):
    """强退一个不存在的 tokenId,应该提示会话不存在"""
    r = await client.delete(f"{API}/online/this-is-not-a-real-token", headers=auth_headers)
    # 不报错,但返回"会话不存在或已过期"
    body = r.json()
    assert body["code"] == 200
    assert "不存在" in body["msg"] or "过期" in body["msg"]


@pytest.mark.asyncio
async def test_batch_force_logout(client, redis_client, auth_headers):
    """批量强退"""
    # 1. 多登录两个用户(共 3 个会话,1 个是 auth_headers 那个)
    t1 = await _login(client, redis_client, password="admin123")
    t2 = await _login(client, redis_client, password="admin123")

    # 2. 批量强退 t1, t2
    r = await client.request(
        "DELETE",
        f"{API}/online",
        headers=auth_headers,
        json={"tokenIds": [t1, t2]},
    )
    assert r.json()["code"] == 200
    data = r.json()["data"]
    assert data["forced"] == 2
    assert data["total"] == 2

    # 3. t1 t2 都应被拉黑
    assert await redis_client.exists(RedisKeys.JWT_BLACKLIST.format(token=t1)) == 1
    assert await redis_client.exists(RedisKeys.JWT_BLACKLIST.format(token=t2)) == 1


@pytest.mark.asyncio
async def test_logout_clears_online(client, redis_client):
    """登出后,online 记录应该被清掉"""
    token = await _login(client, redis_client, password="admin123")
    key = RedisKeys.ONLINE_USER.format(token=token)
    assert await redis_client.exists(key) == 1

    headers = {"Authorization": f"Bearer {token}"}
    r = await client.post(f"{API}/auth/logout", headers=headers)
    assert r.json()["code"] == 200

    assert await redis_client.exists(key) == 0


@pytest.mark.asyncio
async def test_online_list_filter_by_ip(client, redis_client, auth_headers):
    """按 IP 过滤在线用户"""
    r = await client.get(
        f"{API}/online/list?ipaddr=127.0.0.1&page_size=50",
        headers=auth_headers,
    )
    assert r.json()["code"] == 200
    # 测试环境的 IP 应该是 127.0.0.1(testclient)
    for row in r.json()["data"]["rows"]:
        assert "127.0.0.1" in (row.get("ipaddr") or "")


@pytest.mark.asyncio
async def test_parse_user_agent_basic():
    """UA 解析工具单元测试"""
    from app.utils.user_agent import parse_user_agent

    # Chrome on Windows
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    r = parse_user_agent(ua)
    assert r["os"] == "Windows"
    assert r["browser"] == "Chrome"

    # Edge on Windows
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
    r = parse_user_agent(ua)
    assert r["browser"] == "Edge"

    # iPhone
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    r = parse_user_agent(ua)
    assert r["os"] == "iOS"
    assert r["browser"] == "Safari"

    # WeChat
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.45(0x18002d39) NetType/WIFI Language/zh_CN"
    r = parse_user_agent(ua)
    assert r["browser"] == "WeChat"

    # 空字符串
    r = parse_user_agent("")
    assert r == {"os": "Unknown", "browser": "Unknown"}

    # None
    r = parse_user_agent(None)
    assert r == {"os": "Unknown", "browser": "Unknown"}
