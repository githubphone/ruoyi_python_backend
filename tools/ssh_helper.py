"""
RuoYi-Python SSH 助手
===================

用 paramiko 在 Windows 上自动化操作局域网内的 Mac 开发机。
支持:
  - 执行远程命令
  - 上传/下载文件
  - 配置 SSH key 免密登录(setup-key)
  - 端口连通性测试

用法:
  python tools/ssh_helper.py exec "docker ps"
  python tools/ssh_helper.py exec "ls -la ~/ruoyi-dev"
  python tools/ssh_helper.py upload <local> <remote>
  python tools/ssh_helper.py download <remote> <local>
  python tools/ssh_helper.py setup-key
  python tools/ssh_helper.py test

环境变量(可选):
  RUOYI_MAC_HOST  默认 10.10.10.51
  RUOYI_MAC_USER  默认 phonezhou
  RUOYI_MAC_PASSWORD  (若已配 SSH key 可不设)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import paramiko


HOST = os.environ.get("RUOYI_MAC_HOST", "10.10.10.51")
USER = os.environ.get("RUOYI_MAC_USER", "phonezhou")
PASSWORD = os.environ.get("RUOYI_MAC_PASSWORD", "")
PORT = 22

# Mac 端常用 PATH(zsh 非交互模式下不自动加载 /etc/paths,需手动注入)
MAC_PATH = "/usr/local/bin:/opt/homebrew/bin:/Library/Frameworks/Python.framework/Versions/3.13/bin:/Library/Frameworks/Python.framework/Versions/3.12/bin:$HOME/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Windows 这边的 SSH 公钥位置
WIN_SSH_DIR = Path.home() / ".ssh"
WIN_SSH_KEY = WIN_SSH_DIR / "id_ed25519"
WIN_SSH_PUB = WIN_SSH_DIR / "id_ed25519.pub"


def _make_client() -> paramiko.SSHClient:
    """创建 SSH 客户端(优先 key,fallback 密码)"""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    # 优先用 SSH key(如果存在)
    if WIN_SSH_KEY.exists():
        try:
            client.connect(HOST, port=PORT, username=USER, key_filename=str(WIN_SSH_KEY), timeout=10)
            return client
        except paramiko.AuthenticationException:
            pass  # 静默 fallback 到密码
        except Exception:
            pass

    # fallback 密码
    if PASSWORD:
        client.connect(HOST, port=PORT, username=USER, password=PASSWORD, timeout=10)
        return client

    raise RuntimeError("Neither SSH key nor password configured. Run setup-key first.")


def cmd_exec(remote_cmd: str) -> int:
    """在 Mac 上执行命令,打印 stdout/stderr/exit code"""
    # zsh 非交互模式不加载 /etc/paths,自动注入 PATH
    full_cmd = f'export PATH="{MAC_PATH}" && {remote_cmd}'
    print(f"[ssh] {USER}@{HOST}: {remote_cmd}")
    client = _make_client()
    try:
        stdin, stdout, stderr = client.exec_command(full_cmd, timeout=300)
        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")
        if out:
            print(out, end="")
        if err:
            print(err, end="", file=sys.stderr)
        rc = stdout.channel.recv_exit_status()
        print(f"[exit] {rc}")
        return rc
    finally:
        client.close()


def cmd_upload(local: str, remote: str) -> int:
    """上传文件到 Mac"""
    p = Path(local)
    if not p.exists():
        print(f"[error] local file not found: {local}", file=sys.stderr)
        return 1
    print(f"[upload] {local} -> {USER}@{HOST}:{remote}")
    client = _make_client()
    try:
        sftp = client.open_sftp()
        sftp.put(str(p), remote)
        sftp.chmod(remote, 0o644)
        sftp.close()
        print("[ok] uploaded")
        return 0
    finally:
        client.close()


def cmd_download(remote: str, local: str) -> int:
    """从 Mac 下载文件"""
    print(f"[download] {USER}@{HOST}:{remote} -> {local}")
    client = _make_client()
    try:
        sftp = client.open_sftp()
        sftp.get(remote, local)
        sftp.close()
        print("[ok] downloaded")
        return 0
    finally:
        client.close()


def cmd_setup_key() -> int:
    """生成 SSH key,把公钥传到 Mac,实现免密登录"""
    import subprocess

    # 1. 检查/生成 key
    if not WIN_SSH_KEY.exists():
        print(f"[gen] generating SSH key at {WIN_SSH_DIR}")
        WIN_SSH_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(WIN_SSH_KEY), "-C", "ruoyi-python-mac"],
            check=True,
        )
    else:
        print(f"[skip] SSH key already exists at {WIN_SSH_KEY}")

    pub_key = WIN_SSH_PUB.read_text().strip()
    print(f"[pub-key] {pub_key[:60]}...")

    # 2. 把公钥推到 Mac
    setup_script = f"""
mkdir -p ~/.ssh && chmod 700 ~/.ssh
touch ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
grep -qxF '{pub_key}' ~/.ssh/authorized_keys 2>/dev/null || echo '{pub_key}' >> ~/.ssh/authorized_keys
echo '=== authorized_keys after ==='
cat ~/.ssh/authorized_keys | tail -3
"""

    print("[push] uploading public key to Mac...")
    rc = cmd_exec(setup_script)
    if rc != 0:
        print("[error] failed to push public key", file=sys.stderr)
        return rc

    # 3. 验证免密登录
    print("[verify] testing key-based login...")
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(HOST, port=PORT, username=USER, key_filename=str(WIN_SSH_KEY), timeout=10)
        stdin, stdout, stderr = client.exec_command("echo 'OK: key-based login works' && whoami")
        print(stdout.read().decode())
        client.close()
        print("[success] from now on, no password needed!")
        return 0
    except Exception as e:
        print(f"[error] key-based login failed: {e}", file=sys.stderr)
        return 1


def cmd_test() -> int:
    """测试连通性 + 显示系统信息"""
    print(f"[test] connecting to {USER}@{HOST}:{PORT}...")
    try:
        client = _make_client()
    except Exception as e:
        print(f"[fail] {e}", file=sys.stderr)
        return 1

    info_script = """
echo "=== hostname ===" && hostname
echo "=== os ===" && uname -a
echo "=== docker ===" && docker --version
echo "=== docker compose ===" && docker compose version
echo "=== running containers ===" && docker ps --format "table {{.Names}}\\t{{.Status}}\\t{{.Ports}}"
echo "=== mysql check ===" && docker exec ruoyi-mysql mysql -uroot -pruoyi@123 -e "SHOW DATABASES;" 2>&1 | head -10
echo "=== redis check ===" && docker exec ruoyi-redis redis-cli ping 2>&1
echo "=== ip ===" && ipconfig getifaddr en0
echo "=== free disk ===" && df -h / | tail -1
"""
    rc = cmd_exec(info_script)
    client.close()
    return rc


def main():
    parser = argparse.ArgumentParser(description="RuoYi-Python SSH 助手")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_exec = sub.add_parser("exec", help="执行远程命令")
    p_exec.add_argument("command", nargs=argparse.REMAINDER, help="要执行的命令")

    p_up = sub.add_parser("upload", help="上传文件")
    p_up.add_argument("local")
    p_up.add_argument("remote")

    p_dl = sub.add_parser("download", help="下载文件")
    p_dl.add_argument("remote")
    p_dl.add_argument("local")

    sub.add_parser("setup-key", help="配置 SSH key 免密登录")
    sub.add_parser("test", help="测试连通性 + 系统信息")

    args = parser.parse_args()

    if args.cmd == "exec":
        cmd = " ".join(args.command) if isinstance(args.command, list) else args.command
        sys.exit(cmd_exec(cmd))
    elif args.cmd == "upload":
        sys.exit(cmd_upload(args.local, args.remote))
    elif args.cmd == "download":
        sys.exit(cmd_download(args.remote, args.local))
    elif args.cmd == "setup-key":
        sys.exit(cmd_setup_key())
    elif args.cmd == "test":
        sys.exit(cmd_test())


if __name__ == "__main__":
    main()