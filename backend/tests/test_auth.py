"""认证接口测试"""

from __future__ import annotations

import pytest

API = "/api/v1"


@pytest.mark.asyncio
async def test_health(client):
    """/health 应该返回 200"""
    r = await client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["app"] == "RuoYi-Python"


@pytest.mark.asyncio
async def test_captcha_image(client):
    """验证码接口应该返回图片和 uuid"""
    r = await client.get(f"{API}/auth/captchaImage")
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 200
    cap = body["data"]
    assert cap["captcha_enabled"] is True
    assert cap["img"].startswith("data:image/png;base64,")
    assert len(cap["uuid"]) > 16


@pytest.mark.asyncio
async def test_login_success(client, redis_client, admin_token):
    """登录成功应该返回 token"""
    assert admin_token
    assert len(admin_token) > 50


@pytest.mark.asyncio
async def test_login_wrong_password(client, redis_client):
    """密码错误应该返回 1001"""
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    code = await redis_client.get(f"captcha:{cap['uuid']}")

    r = await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "wrong-password", "code": code, "uuid": cap["uuid"]},
    )
    body = r.json()
    assert body["code"] == 1001
    assert "密码" in body["msg"]


@pytest.mark.asyncio
async def test_login_missing_captcha(client):
    """缺验证码应该返回 1001"""
    r = await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    body = r.json()
    assert body["code"] == 1001
    assert "验证码" in body["msg"]


@pytest.mark.asyncio
async def test_login_wrong_captcha(client):
    """验证码错误应该返回 1001"""
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]

    r = await client.post(
        f"{API}/auth/login",
        json={"username": "admin", "password": "admin123", "code": "0000", "uuid": cap["uuid"]},
    )
    body = r.json()
    assert body["code"] == 1001


@pytest.mark.asyncio
async def test_get_info_without_token(client):
    """不带 token 应该返回 401"""
    r = await client.get(f"{API}/auth/getInfo")
    body = r.json()
    assert body["code"] == 401


@pytest.mark.asyncio
async def test_get_info_with_token(client, auth_headers):
    """带 token 应该返回用户信息(注意:前端是 camelCase,匹配 RuoYi Vue3 store)"""
    r = await client.get(f"{API}/auth/getInfo", headers=auth_headers)
    body = r.json()
    assert body["code"] == 200
    user = body["data"]["user"]
    assert user["userName"] == "admin"
    assert "admin" in body["data"]["roles"]


@pytest.mark.asyncio
async def test_logout(client, auth_headers):
    """登出应该成功"""
    r = await client.post(f"{API}/auth/logout", headers=auth_headers)
    assert r.json()["code"] == 200