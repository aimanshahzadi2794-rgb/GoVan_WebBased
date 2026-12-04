"""Persistent Windows supervisor for local GoVan demo services and USB forwarding."""
import argparse
import ctypes
from ctypes import wintypes
import http.client
import os
from pathlib import Path
import shutil
import secrets
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
ADB = Path(os.environ.get("LOCALAPPDATA", "")) / "Android/Sdk/platform-tools/adb.exe"
PRIVATE = Path(os.environ.get("LOCALAPPDATA", "")) / "GoVan"


def healthy(port, path="/"):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response.status == 200
    except OSError:
        return False
    finally:
        connection.close()


def port_open(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def backend():
    sys.path.insert(0, str(ROOT / "backend"))
    import logging
    import uvicorn
    from uvicorn.config import LOGGING_CONFIG

    class AuthStatus(logging.Filter):
        def filter(self, record):
            args = record.args
            if not isinstance(args, tuple) or len(args) != 5:
                return False
            _, method, path, _, status = args
            if path not in ("/auth/login", "/auth/me"):
                return False
            record.msg, record.args = "HTTP %s %s %s", (method, path, status)
            return True

    config = dict(LOGGING_CONFIG)
    config["filters"] = {"auth_status": {"()": AuthStatus}}
    config["formatters"]["access"]["format"] = "%(asctime)s %(message)s"
    config["handlers"]["access"]["filters"] = ["auth_status"]
    uvicorn.run(
        "app.main:app", host="0.0.0.0", port=8000, log_config=config
    )


def adb(*args):
    return subprocess.run(
        [str(ADB), *args], capture_output=True, text=True, timeout=8,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def supervise(outbox, serial, database_path=None):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [
        wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR
    ]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    mutex = kernel32.CreateMutexW(
        None, False, "Local\\GoVanMobileDevSupervisor"
    )
    if not mutex:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:
        kernel32.CloseHandle(mutex)
        return
    outbox = outbox.resolve(strict=True)
    private_root = PRIVATE.resolve()
    if not outbox.is_relative_to(private_root) or outbox.name != "outbox":
        raise ValueError("Select the private GoVan development outbox")
    database = Path(database_path or (ROOT / "backend" / "govan.db")).resolve()
    if not database.is_file():
        raise RuntimeError(f"Local SQLite database was not found: {database}")
    signing_key_path = PRIVATE / "local-development-signing-key"
    if not signing_key_path.exists():
        signing_key_path.write_text(secrets.token_urlsafe(64), encoding="utf-8")
    signing_key = signing_key_path.read_text(encoding="utf-8").strip()
    if len(signing_key) < 40:
        raise RuntimeError("Local signing key is invalid; preserve it and restore from the private GoVan config.")

    env = {
        **os.environ,
        "DATABASE_URL": "sqlite:///" + database.as_posix(),
        "GOVAN_SECRET_KEY": signing_key,
        "GOVAN_ENV": "development",
        "GOVAN_AUTO_CREATE_SCHEMA": "0",
        "GOVAN_DEV_EMAIL_OUTBOX_DIR": str(outbox),
        "GOVAN_CORS_ORIGINS": ",".join(
            "http://" + host + ":" + str(port)
            for port in (5173, 5174, 5175, 5180, 5500)
            for host in ("localhost", "127.0.0.1")
        ),
        "GOVAN_DRIVER_VERIFICATION_URL": "http://localhost:5174/",
        "GOVAN_ORG_VERIFICATION_URL": "http://localhost:5500/",
        "GOVAN_MANAGER_ACTIVATION_URL": "http://localhost:5173/",
    }
    logs = PRIVATE / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    status_path = outbox.parent / "mobile-auth-status.log"
    processes = {}
    log_handles = []
    retry_after = {}
    last = {}

    def event(key, value):
        if last.get(key) != value:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            line = f"{stamp} {key} {value}"
            with status_path.open("a", encoding="utf-8") as status:
                print(line, file=status, flush=True)
            last[key] = value

    node = shutil.which("node")
    specs = [
        (8000, "/health", "backend", [
            sys.executable, str(Path(__file__).resolve()), "--backend",
        ]),
        (5173, "/", "admin-web", [
            node or "node", "node_modules/vite/bin/vite.js",
            "--host", "0.0.0.0", "--port", "5173", "--strictPort",
        ]),
        (5174, "/", "govan-app", [
            node or "node", "node_modules/vite/bin/vite.js",
            "--host", "0.0.0.0", "--port", "5174", "--strictPort",
        ]),
        (5175, "/", "admin-web", [
            node or "node", "node_modules/vite/bin/vite.js",
            "--host", "0.0.0.0", "--port", "5175", "--strictPort",
            "--mode", "superadmin",
        ]),
        (5500, "/INDEX.HTML", "GOVAN-WEBSITE", [
            sys.executable, "-m", "http.server", "5500",
            "--bind", "0.0.0.0", "--directory", str(ROOT / "GOVAN-WEBSITE"),
        ]),
    ]
    for port, _, cwd, _ in specs:
        if cwd in ("admin-web", "govan-app") and not (ROOT / cwd / "node_modules").is_dir():
            raise RuntimeError(f"Dependencies are missing for {cwd}; run npm install in that folder.")

    event("SQLite", str(database))
    event("URLs", "API 8000; Admin 5173; Parent PWA 5174; Super Admin 5175; Public site 5500")

    while True:
        for port, path, cwd, command in specs:
            key = str(port)
            ok = healthy(port, path)
            if ok:
                event(key, "healthy")
                continue
            process = processes.get(port)
            if process is not None and process.poll() is None:
                event(key, "starting; health check pending")
                continue
            if time.monotonic() < retry_after.get(port, 0):
                event(key, "start failed; waiting before retry")
                continue
            if port_open(port):
                event(key, "occupied by a service that failed its health check; refusing duplicate")
                continue
            logfile = (logs / f"service-{port}.log").open("a", encoding="utf-8")
            log_handles.append(logfile)
            try:
                processes[port] = subprocess.Popen(
                    command,
                    cwd=ROOT / cwd,
                    env=env,
                    stdout=logfile,
                    stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                retry_after[port] = time.monotonic() + 10
                event(key, f"started PID {processes[port].pid}")
            except Exception as exc:
                event(key, f"start failed: {type(exc).__name__}; see {logs / f'service-{port}.log'}")

        try:
            if ADB.is_file():
                listing = adb("devices")
                if listing.returncode:
                    adb("start-server")
                    listing = adb("devices")
                devices = []
                for line in listing.stdout.splitlines()[1:]:
                    fields = line.split()
                    if len(fields) >= 2 and fields[1] == "device":
                        devices.append(fields[0])
                if serial:
                    devices = [item for item in devices if item == serial]
                if devices:
                    good = 0
                    for device in devices:
                        for port in (8000, 5173, 5174, 5175, 5500):
                            endpoint = f"tcp:{port}"
                            rules = adb("-s", device, "reverse", "--list")
                            if not any(
                                line.split()[-2:] == [endpoint, endpoint]
                                for line in rules.stdout.splitlines()
                            ):
                                result = adb("-s", device, "reverse", endpoint, endpoint)
                                if result.returncode:
                                    event(endpoint, "forward failed; reconnect/authorize USB")
                                else:
                                    event(endpoint, "forwarded")
                        state = adb("-s", device, "get-state")
                        if state.returncode == 0 and state.stdout.strip() == "device":
                            good += 1
                    event("USB", f"{good} authorized device(s); forwarding refreshed")
                elif "unauthorized" in listing.stdout:
                    event("USB", "phone is unauthorized; accept the USB debugging prompt")
                else:
                    event("USB", "waiting for authorized Android phone")
            else:
                event("USB", "ADB not installed at the Android SDK path")
        except (OSError, subprocess.TimeoutExpired):
            event("USB", "ADB unavailable; reconnect or authorize the phone")

        time.sleep(4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", action="store_true")
    parser.add_argument("--outbox", type=Path)
    parser.add_argument("--serial")
    parser.add_argument("--database", type=Path, help="SQLite database to use; defaults to backend/govan.db")
    args = parser.parse_args()
    if args.backend:
        backend()
    else:
        if args.outbox is None:
            raise SystemExit("--outbox must point to the private development outbox")
        supervise(args.outbox, args.serial, args.database)
