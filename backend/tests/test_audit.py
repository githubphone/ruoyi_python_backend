"""操作日志 + 登录日志接口测试"""

from __future__ import annotations

import asyncio

import pytest

API = "/api/v1"


@pytest.mark.asyncio
async def test_loginlog_list_empty_after_clean(client, auth_headers):
    """清空后再列表,total 应该 = 0"""
    await client.delete(f"{API}/loginlog/clean", headers=auth_headers)
    r = await client.get(f"{API}/loginlog/list", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    assert body["data"]["total"] == 0


@pytest.mark.asyncio
async def test_loginlog_records_success(client, redis_client, auth_headers):
    """登录成功应该有 sys_login_log 记录"""
    await client.delete(f"{API}/loginlog/clean", headers=auth_headers)

    # 重新登录
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")
    await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "admin123", "code": code, "uuid": cap["uuid"]},
    )

    # 列表应该有记录
    await asyncio.sleep(0.5)  # 异步落库,稍等
    r = await client.get(f"{API}/loginlog/list", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    rows = body["data"]["rows"]
    assert len(rows) >= 1
    # 最新一条应该是登录成功
    assert rows[0]["user_name"] == "admin"
    assert rows[0]["status"] == "0"  # 0 = 成功


@pytest.mark.asyncio
async def test_loginlog_records_failure(client, redis_client, auth_headers):
    """登录失败应该记录 status=1"""
    await client.delete(f"{API}/loginlog/clean", headers=auth_headers)

    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")
    await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "wrong", "code": code, "uuid": cap["uuid"]},
    )

    await asyncio.sleep(0.5)
    r = await client.get(f"{API}/loginlog/list?status=1", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    rows = body["data"]["rows"]
    assert any(row["status"] == "1" for row in rows)


@pytest.mark.asyncio
async def test_operlog_after_logout(client, auth_headers):
    """登出后操作日志应该有记录(@Log 装饰器)"""
    await client.delete(f"{API}/operlog/clean", headers=auth_headers)

    # 登出
    r = await client.post(f"{API}/auth/logout", headers=auth_headers)
    assert r.status_code == 200

    await asyncio.sleep(0.5)  # 异步落库
    r = await client.get(f"{API}/operlog/list", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    rows = body["data"]["rows"]
    assert any(row["title"] == "用户登出" for row in rows)


@pytest.mark.asyncio
async def test_operlog_clean(client, auth_headers):
    """清空操作日志:清空操作本身会被 @Log 记录,所以 clean 后最多 1 条"""
    r = await client.delete(f"{API}/operlog/clean", headers=auth_headers)
    assert r.json()["code"] == 200

    # clean 本身被 @Log 装饰器记录,所以至少有 1 条(clean 自身)
    r = await client.get(f"{API}/operlog/list", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    assert body["data"]["total"] >= 1
    # 那一条应该是 clean 操作
    rows = body["data"]["rows"]
    assert any(row["title"] == "操作日志" and row["business_type"] == "9" for row in rows)


@pytest.mark.asyncio
async def test_login_lockout(client, redis_client, auth_headers):
    """连续输错 5 次应该锁定账号"""
    username = "locktest_user"
    for i in range(5):
        r = await client.get(f"{API}/auth/captchaImage")
        cap = r.json()["data"]
        code = await redis_client.get(f"captcha:{cap['uuid']}")
        await client.post(
            f"{API}/auth/login",
            json={"username": username, "password": f"wrong{i}", "code": code, "uuid": cap["uuid"]},
        )

    # 第 6 次应该被锁
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")
    r = await client.post(
        f"{API}/auth/login",
        json={"username": username, "password": "anything", "code": code, "uuid": cap["uuid"]},
    )
    body = r.json()
    assert "锁定" in body["msg"]


@pytest.mark.asyncio
async def test_unlock(client, redis_client, auth_headers):
    """解锁应该清除锁定状态"""
    username = "unlocktest_user"
    # 触发锁定
    for i in range(5):
        r = await client.get(f"{API}/auth/captchaImage")
        cap = r.json()["data"]
        code = await redis_client.get(f"captcha:{cap['uuid']}")
        await client.post(
            f"{API}/auth/login",
            json={"username": username, "password": f"wrong{i}", "code": code, "uuid": cap["uuid"]},
        )

    # 解锁
    r = await client.get(f"{API}/loginlog/unlock/{username}", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    assert body["data"]["lock_cleared"] is True