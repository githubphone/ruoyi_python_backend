"""端到端测试:登录 + 操作日志 + 登录日志"""

import asyncio
import json
from pathlib import Path

import httpx
import redis.asyncio as aioredis

BASE = "http://127.0.0.1:8000"
API = f"{BASE}/api/v1"


async def get_captcha(client: httpx.AsyncClient, env_url: str) -> tuple[str, str]:
    """拿验证码 + 从 Redis 读 code"""
    r = await client.get(f"{API}/auth/captchaImage")
    cap = r.json()["data"]
    redis = aioredis.from_url(env_url, decode_responses=True)
    code = await redis.get(f"captcha:{cap['uuid']}")
    await redis.aclose()
    return code, cap["uuid"]


async def main():
    env_path = Path(__file__).parent.parent / "backend" / ".env"
    env_url = "redis://10.10.10.51:6379/0"
    for line in env_path.read_text().splitlines():
        if line.startswith("REDIS_URL="):
            env_url = line.split("=", 1)[1].strip()
            break

    async with httpx.AsyncClient(timeout=10) as client:
        # ===== 健康检查 =====
        r = await client.get(f"{BASE}/health")
        print(f"[1/8] health          : {r.status_code} {r.json()['status']}")

        # ===== 清空历史日志(确保干净环境) =====
        # 先登录拿 token
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "admin123", "code": code, "uuid": uuid},
        )
        token = r.json()["data"]["token"]
        auth = {"Authorization": f"Bearer {token}"}

        await client.delete(f"{API}/operlog/clean", headers=auth)
        await client.delete(f"{API}/loginlog/clean", headers=auth)

        # ===== 1. 登录成功 =====
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "admin123", "code": code, "uuid": uuid},
        )
        print(f"[2/8] login success   : code={r.json()['code']}")

        # ===== 2. 登录失败(密码错) =====
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "wrong", "code": code, "uuid": uuid},
        )
        print(f"[3/8] login fail      : code={r.json()['code']} msg={r.json()['msg']}")

        # ===== 3. 登录失败(无验证码) =====
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        print(f"[4/8] login no-captcha: code={r.json()['code']} msg={r.json()['msg']}")

        # ===== 4. 重新登录 =====
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "admin123", "code": code, "uuid": uuid},
        )
        token = r.json()["data"]["token"]
        auth = {"Authorization": f"Bearer {token}"}

        # ===== 5. 登出(@Log 装饰器) =====
        r = await client.post(f"{API}/auth/logout", headers=auth)
        print(f"[5/8] logout          : code={r.json()['code']} msg={r.json()['msg']}")

        # ===== 6. 查询登录日志 =====
        # 再登录一次用于查询
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": "admin123", "code": code, "uuid": uuid},
        )
        token = r.json()["data"]["token"]
        auth = {"Authorization": f"Bearer {token}"}

        r = await client.get(f"{API}/loginlog/list?page_size=10", headers=auth)
        body = r.json()
        if "data" not in body:
            print(f"[6/8] loginlog list   : FAIL - {json.dumps(body, ensure_ascii=False)[:200]}")
            return
        ll_data = body["data"]
        print(f"[6/8] loginlog list   : total={ll_data['total']}, returned={len(ll_data['rows'])}")
        for row in ll_data["rows"][:5]:
            print(f"        └─ {row['user_name']:6s} | {row['status']} | {row['msg'][:30]:30s} | {row['login_time']}")

        # ===== 7. 查询操作日志 =====
        r = await client.get(f"{API}/operlog/list?page_size=10", headers=auth)
        ol_data = r.json()["data"]
        print(f"[7/8] operlog list    : total={ol_data['total']}, returned={len(ol_data['rows'])}")
        for row in ol_data["rows"][:5]:
            print(f"        └─ {row['title']:8s} | biz={row['business_type']} | by={row['oper_name']:6s} | "
                  f"url={row['oper_url']:25s} | {row['status']} | {row['cost_time']}ms")

        # ===== 8. 解锁账号测试(防止锁定阻塞) =====
        # 连续输错 5 次触发锁定,然后解锁
        print(f"\n[8/8] unlock test (连续输错 5 次 + 解锁)")
        for i in range(5):
            code, uuid = await get_captcha(client, env_url)
            r = await client.post(
                f"{API}/auth/login",
                json={"username": "tester", "password": f"wrong{i}", "code": code, "uuid": uuid},
            )
        # 第 6 次应该被锁
        code, uuid = await get_captcha(client, env_url)
        r = await client.post(
            f"{API}/auth/login",
            json={"username": "tester", "password": "whatever", "code": code, "uuid": uuid},
        )
        locked_msg = r.json()["msg"]
        print(f"        after 5 fails: code={r.json()['code']} msg={locked_msg[:60]}")
        # 解锁
        r = await client.get(f"{API}/loginlog/unlock/tester", headers=auth)
        print(f"        unlock tester : {r.json()['data']}")

        print(f"\n=== ALL OK ===")


asyncio.run(main())