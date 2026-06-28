#!/usr/bin/env python3
"""完全删除 credsStore,让 docker pull 公开镜像不查凭证"""
import json
import os

p = os.path.expanduser("~/.docker/config.json")
if os.path.exists(p):
    with open(p) as f:
        c = json.load(f)
else:
    c = {}

# 删除 credsStore
c.pop("credsStore", None)
c.pop("credHelpers", None)
c["experimental"] = "enabled"

with open(p, "w") as f:
    json.dump(c, f, indent=2)
print("=== config after fix ===")
print(open(p).read())
print("[done] credsStore removed")