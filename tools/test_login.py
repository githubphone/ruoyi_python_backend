"""端到端测试:登录流程"""

import asyncio
import base64
import json
import re
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api/v1"


async def main():
    async with httpx.AsyncClient(timeout=10) as client:
        # 1. 健康检查
        r = await client.get("http://127.0.0.1:8000/health")
        print(f"[health] {r.status_code} {r.json()}")

        # 2. 拿验证码
        r = await client.get(f"{BASE}/auth/captchaImage")
        data = r.json()
        assert data["code"] == 200, f"captcha fail: {data}"
        cap = data["data"]
        print(f"[captcha] enabled={cap['captcha_enabled']} uuid={cap['uuid'][:8]}...")

        # 把 base64 图片保存(可选)
        if cap["img"]:
            img_b64 = cap["img"].split(",", 1)[1]
            with open("D:/ruoyi-python/logs/captcha.png", "wb") as f:
                f.write(base64.b64decode(img_b64))
            print(f"[captcha] saved to D:/ruoyi-python/logs/captcha.png ({len(img_b64)} chars)")

        # 3. 解析算术题(从图片描述里我们直接绕过,接口会用 uuid 查真值)
        # 这里我们先调用 login 但不传验证码,看错误信息
        # 然后用 OCR 或者手动从图片识别 —— 简化起见,我们从 Redis 拿 code
        # 实际上:代码里 captcha 是 "1+2=?@3" 这种格式,可以用更简单方式
        # 这里我们让后端把验证码 code 通过 response 一起返回(开发模式),或者:
        # 最简单:从图片描述直接读 —— 但图片是 base64 编码的,没法直接读

        # 改成:从 Windows 直接连 Mac 上的 Redis 拿 code
        # 测试脚本要用 backend venv 跑(因为依赖 redis 包)
        import redis.asyncio as aioredis
        import os

        # 读取 .env 里的 REDIS_URL
        env_url = "redis://10.10.10.51:6379/0"  # 默认值
        env_path = Path(__file__).parent.parent / "backend" / ".env"
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith("REDIS_URL="):
                    env_url = line.split("=", 1)[1].strip()
                    break

        r = aioredis.from_url(env_url, decode_responses=True)
        code = await r.get(f"captcha:{cap['uuid']}")
        await r.aclose()
        print(f"[captcha-code from redis] {code!r}")

        if not code:
            # fallback:手动模式,只测密码错误场景
            print("[warn] no code, skip login test")
            return

        # 4. 登录
        r = await client.post(
            f"{BASE}/auth/login",
            json={"username": "admin", "password": "admin123", "code": code, "uuid": cap["uuid"]},
        )
        login_data = r.json()
        print(f"[login] code={login_data['code']} msg={login_data['msg']}")
        if login_data["code"] != 200:
            print(f"[login] FULL: {json.dumps(login_data, ensure_ascii=False)}")
            return

        token = login_data["data"]["token"]
        print(f"[login] token (first 40 chars): {token[:40]}...")

        # 5. 拿用户信息
        r = await client.get(f"{BASE}/auth/getInfo", headers={"Authorization": f"Bearer {token}"})
        info = r.json()
        print(f"[getInfo] code={info['code']}")
        if info["code"] == 200:
            user = info["data"]["user"]
            print(f"[user] {user['user_name']} ({user['nick_name']}) roles={info['data']['roles']}")
        else:
            print(f"[getInfo] {info}")

        # 6. 错误密码测试(需要新 captcha)
        r2 = await client.get(f"{BASE}/auth/captchaImage")
        cap2 = r2.json()["data"]
        # 从 Redis 拿新 code
        r = aioredis.from_url(env_url, decode_responses=True)
        code2 = await r.get(f"captcha:{cap2['uuid']}")
        await r.aclose()
        r2 = await client.post(
            f"{BASE}/auth/login",
            json={"username": "admin", "password": "wrong", "code": code2, "uuid": cap2["uuid"]},
        )
        err = r2.json()
        print(f"[bad-pwd] code={err['code']} msg={err['msg']}")

        # 7. 不带 token 访问
        r3 = await client.get(f"{BASE}/auth/getInfo")
        noauth = r3.json()
        print(f"[no-token] code={noauth['code']} msg={noauth['msg']}")


asyncio.run(main())