"""Vite dev server 后台启动器"""

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
PID_FILE = Path(__file__).resolve().parent / ".vite.pid"
LOG_FILE = FRONTEND_DIR.parent / "logs" / "vite.out"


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


def start():
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text().strip())
        if _is_alive(pid):
            print(f"[already] vite running pid={pid}")
            return
        PID_FILE.unlink()

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_f = open(LOG_FILE, "ab", buffering=0)

    env = os.environ.copy()
    env["FORCE_COLOR"] = "0"

    # Windows 上 npm 是 .cmd,直接调用需要 shell=True 或者用 .cmd 后缀
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    proc = subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--host", "127.0.0.1"],
        cwd=str(FRONTEND_DIR),
        env=env,
        stdout=log_f,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )

    PID_FILE.write_text(str(proc.pid))
    print(f"[start] vite pid={proc.pid}, logs -> {LOG_FILE}")
    time.sleep(8)  # 等 vite 启动
    print(_status())


def stop():
    if not PID_FILE.exists():
        print("[stop] no pid file")
        return
    pid = int(PID_FILE.read_text().strip())
    if _is_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
            for _ in range(10):
                if not _is_alive(pid):
                    break
                time.sleep(0.5)
            if _is_alive(pid):
                os.kill(pid, signal.SIGKILL)
        except Exception as e:
            print(f"[stop] error: {e}")
    PID_FILE.unlink(missing_ok=True)
    print("[stop] done")


def restart():
    stop()
    time.sleep(1)
    start()


def status():
    print(_status())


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