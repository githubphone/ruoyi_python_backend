#!/usr/bin/env python3
"""绕过 docker CLI,直接通过 daemon socket 操作 docker"""
import json
import os
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DOCKER_HOST = "unix:///var/run/docker.sock"
API = "http://localhost/v1.41"


def call(method, path, data=None, raw=False):
    """通过 unix socket 调 docker API"""
    import http.client
    sock_path = "/var/run/docker.sock"
    conn = http.client.HTTPConnection("localhost", timeout=300)
    # monkey-patch to use unix socket
    import socket as _socket

    class UnixHTTPConnection(http.client.HTTPConnection):
        def __init__(self, path):
            super().__init__("localhost")
            self._path = path

        def connect(self):
            s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
            s.connect(self._path)
            self.sock = s

    conn = UnixHTTPConnection(sock_path)
    headers = {"Content-Type": "application/json"} if data else {}
    body = json.dumps(data) if data else None
    conn.request(method, path, body, headers)
    resp = conn.getresponse()
    if raw:
        return resp
    return json.loads(resp.read().decode())


def list_images():
    return call("GET", "/images/json")


def pull(image, tag="latest"):
    print(f"[pull] {image}:{tag}")
    path = f"/images/create?fromImage={image}&tag={tag}"
    resp = call("POST", path, raw=True)
    # 流式输出
    for line in resp:
        if line.strip():
            print(f"  {line.decode().strip()}")
    return resp.status == 200


def create_container(config):
    return call("POST", "/containers/create", config)


def start(cid):
    return call("POST", f"/containers/{cid}/start")


def list_containers(all_=True):
    return call("GET", f"/containers/json?all={'true' if all_ else 'false'}")


def up_compose(compose_file):
    """用 docker-compose 风格的逻辑启动 stack"""
    with open(compose_file) as f:
        compose = import_yaml(f.read())
    print(f"[compose] loaded {compose_file}")
    for svc_name, svc in compose.get("services", {}).items():
        image = svc["image"]
        # pull image
        if ":" in image:
            img, tag = image.rsplit(":", 1)
        else:
            img, tag = image, "latest"
        pull(img, tag)
        # create container
        env = [f"{k}={v}" for k, v in svc.get("environment", {}).items()]
        cmd = svc.get("command")
        if isinstance(cmd, list):
            cmd = " ".join(cmd)
        ports = {}
        for p in svc.get("ports", []):
            if isinstance(p, str) and ":" in p:
                host_p, container_p = p.split(":")
                ports[f"{container_p}/tcp"] = [{"HostPort": host_p}]
        host_config = {
            "PortBindings": {
                f"{hp.split(':')[-1]}/tcp": [{"HostPort": hp.split(":")[0]}]
                for hp in svc.get("ports", [])
                if ":" in hp
            },
            "RestartPolicy": {"Name": svc.get("restart", "no")},
            "Mounts": [
                {
                    "Type": "volume" if not src.startswith("./") and not src.startswith("/") else "bind",
                    "Source": src.split(":")[0],
                    "Target": src.split(":")[1],
                    "ReadOnly": src.endswith(":ro"),
                }
                for src in svc.get("volumes", [])
            ],
        }
        config = {
            "Image": image,
            "Env": env,
            "Cmd": cmd.split() if cmd else None,
            "ExposedPorts": {f"{hp.split(':')[-1]}/tcp": {} for hp in svc.get("ports", []) if ":" in hp},
            "HostConfig": host_config,
            "name": svc.get("container_name", svc_name),
        }
        config["Cmd"] = config["Cmd"] or None
        # 用 command 数组
        if isinstance(svc.get("command"), list):
            config["Cmd"] = svc["command"]
        try:
            r = create_container(config)
            cid = r["Id"]
            print(f"[create] {svc_name} -> {cid[:12]}")
            start(cid)
            print(f"[start] {svc_name} OK")
        except Exception as e:
            print(f"[error] {svc_name}: {e}")


def import_yaml(text):
    """轻量级 YAML 解析,只支持 docker-compose 子集"""
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:
        # fallback:用 pip install pyyaml
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pyyaml"], check=True)
        import yaml
        return yaml.safe_load(text)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for img in list_images():
            tags = img.get("RepoTags", ["<none>"])
            print(" -", tags[0] if tags else "<none>", f"({img.get('Id', '')[:19]})")
    elif cmd == "pull":
        image = sys.argv[2]
        tag = sys.argv[3] if len(sys.argv) > 3 else "latest"
        pull(image, tag)
    elif cmd == "compose-up":
        compose_file = sys.argv[2]
        up_compose(compose_file)
    elif cmd == "ps":
        for c in list_containers():
            print(f" {c.get('Names', ['?'])[0]:20s} {c.get('State', '?'):10s} {c.get('Image', '?')}")