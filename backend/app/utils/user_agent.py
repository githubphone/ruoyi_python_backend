"""User-Agent 简易解析

不依赖 user-agents 库,自己写规则覆盖常见场景。
对无法识别的 UA,返回 Unknown,不抛异常。
"""
from __future__ import annotations

import re


def parse_user_agent(ua: str | None) -> dict[str, str]:
    """解析 UA,返回 {os, browser}

    - OS 优先级:Windows > iOS > Android > Mac > Linux > Other
    - Browser 优先级:Edge > Chrome > Firefox > Safari > MicroMessenger > Opera > Other
    """
    if not ua:
        return {"os": "Unknown", "browser": "Unknown"}

    ua_low = ua.lower()

    # ----- OS -----
    os_name = "Unknown"
    if "windows nt" in ua_low:
        # 6.1/6.2/6.3/10.0 → 简化到 "Windows"
        os_name = "Windows"
    elif "iphone" in ua_low or "ipad" in ua_low or "ipod" in ua_low:
        os_name = "iOS"
    elif "android" in ua_low:
        os_name = "Android"
    elif "mac os x" in ua_low and "iphone" not in ua_low and "ipad" not in ua_low:
        os_name = "MacOS"
    elif "linux" in ua_low:
        os_name = "Linux"
    elif "x11" in ua_low or "unix" in ua_low:
        os_name = "Unix"

    # ----- Browser -----
    browser = "Unknown"
    # Edge 优先(基于 Chromium,UA 里也含 Chrome/)
    if re.search(r"edg[e/]", ua_low):
        browser = "Edge"
    elif "micromessenger" in ua_low:
        browser = "WeChat"
    elif "firefox" in ua_low:
        browser = "Firefox"
    elif "opera" in ua_low or "opr/" in ua_low:
        browser = "Opera"
    elif "chrome" in ua_low:
        browser = "Chrome"
    elif "safari" in ua_low:
        browser = "Safari"

    return {"os": os_name, "browser": browser}
