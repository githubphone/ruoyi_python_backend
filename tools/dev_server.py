"""开发服务器启动器 - 后台跑 uvicorn 并提供启停命令"""

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
VENV_PYTHON = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"  # Windows
# VENV_PYTHON = BACKEND_DIR / ".venv" / "bin" / "python"  # Linux/Mac
PID_FILE = Path(__file__).resolve().parent / ".uvicorn.pid"
LOG_FILE = BACKEND_DIR.parent / "logs" / "uvicorn.out"


def start():
    """后台启动 uvicorn"""
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text().strip())
        if _is_alive(pid):
            print(f"[already] uvicorn running pid={pid}")
            return
        PID_FILE.unlink()

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_f = open(LOG_FILE, "ab", buffering=0)

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    # 删除可能影响 venv 选择的变量
    env.pop("VIRTUAL_ENV", None)

    # 直接用 backend 的 venv 里的 python(避免 uv 找到错的 venv)
    proc = subprocess.Popen(
        [
            str(VENV_PYTHON),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--log-level",
            "info",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=log_f,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )

    PID_FILE.write_text(str(proc.pid))
    print(f"[start] uvicorn pid={proc.pid}, logs -> {LOG_FILE}")
    time.sleep(3)
    print(_status())


def stop():
    """停止 uvicorn"""
    if not PID_FILE.exists():
        print("[stop] no pid file, nothing to stop")
        return
    pid = int(PID_FILE.read_text().strip())
    if _is_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
            print(f"[stop] sent SIGTERM to pid={pid}")
            for _ in range(10):
                if not _is_alive(pid):
                    break
                time.sleep(0.5)
            if _is_alive(pid):
                os.kill(pid, signal.SIGKILL)
                print(f"[stop] forced SIGKILL pid={pid}")
        except Exception as e:
            print(f"[stop] error: {e}")
    PID_FILE.unlink(missing_ok=True)


def restart():
    stop()
    time.sleep(1)
    start()


def status():
    print(_status())


def _is_alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return False
        try:
            exitcode = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(h, ctypes.byref(exitcode))
            return ok and exitcode.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(h)
    else:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


def _status() -> str:
    if not PID_FILE.exists():
        return "[status] not running"
    pid = int(PID_FILE.read_text().strip())
    return f"[status] pid={pid} {'alive' if _is_alive(pid) else 'dead'}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start")
    sub.add_parser("stop")
    sub.add_parser("restart")
    sub.add_parser("status")
    args = parser.parse_args()

    {"start": start, "stop": stop, "restart": restart, "status": status}[args.cmd]()