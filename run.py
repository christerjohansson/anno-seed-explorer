"""
Start the Anno 1800 Map Seed Explorer web app locally.

Dev mode:
    .venv\\Scripts\\python.exe run.py            (opens browser automatically)
    set NO_BROWSER=1 && .venv\\Scripts\\python.exe run.py

Frozen (PyInstaller) build:
    Anno1800SeedExplorer.exe
    - no console window; a tray icon lets you reopen the browser or quit the app
    - logs are written to <user_data>/logs/app.log
    - if the app is already running, the existing instance is opened in the browser
"""

from __future__ import annotations

import ctypes
import os
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser

HOST = "127.0.0.1"
PORT = int(os.environ.get("ANNO_EXPLORER_PORT", "8000"))
URL = f"http://{HOST}:{PORT}"
FROZEN = bool(getattr(sys, "frozen", False))
NO_BROWSER = os.environ.get("NO_BROWSER", "").strip() in ("1", "true", "True")
APP_TITLE = "Anno 1800 Map Seed Explorer"
MUTEX_NAME = "Anno1800SeedExplorerMutex"

_mutex_handle = None  # keep the named mutex alive for the lifetime of the process


def _open_browser() -> None:
    try:
        webbrowser.open(URL)
    except Exception:
        pass


def _already_running() -> bool:
    """True if another instance of this app is already serving on our port."""
    try:
        with urllib.request.urlopen(f"{URL}/api/meta?lang=sv", timeout=0.8) as resp:
            body = resp.read(600).decode("utf-8", "ignore")
            return '"maptypes"' in body
    except Exception:
        return False


def _acquire_mutex() -> None:
    """Named mutex so the installer can detect a running instance (AppMutex)."""
    global _mutex_handle
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        _mutex_handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    except Exception:
        _mutex_handle = None


def _setup_windowed_logging():
    """In a windowed build sys.stdout/sys.stderr are None -> write them to a log file."""
    if sys.stdout is not None and sys.stderr is not None:
        return None
    from backend.paths import USER_DATA_DIR

    try:
        log_dir = USER_DATA_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "app.log"
        stream = open(log_path, "a", encoding="utf-8", buffering=1)
    except Exception:
        return None
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream
    return log_path


def _fatal_box(message: str) -> None:
    if os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, APP_TITLE, 0x10)
        except Exception:
            pass
    try:
        print(message)
    except Exception:
        pass


def _run_dev() -> None:
    import uvicorn

    print("=" * 62)
    print("  Anno 1800 Map Seed Explorer")
    print(f"  Oppna i webblasaren: {URL}")
    print("  Stang fonstret eller tryck Ctrl+C for att avsluta.")
    print("=" * 62)
    if not NO_BROWSER:
        threading.Timer(1.4, _open_browser).start()
    uvicorn.run("backend.app:app", host=HOST, port=PORT, log_level="info", reload=False)


def _run_frozen() -> int:
    _setup_windowed_logging()
    from backend.paths import RESOURCE_DIR, USER_DATA_DIR, APP_VERSION
    from backend.app import app as fastapi_app

    print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Starting {APP_TITLE} v{APP_VERSION} (frozen)")
    print(f"  resources: {RESOURCE_DIR}")
    print(f"  user data: {USER_DATA_DIR}")

    # Double-clicking the shortcut twice should just focus the running app.
    if _already_running():
        if not NO_BROWSER:
            _open_browser()
        return 0

    _acquire_mutex()

    import uvicorn

    config = uvicorn.Config(fastapi_app, host=HOST, port=PORT, log_level="warning", access_log=False)
    server = uvicorn.Server(config)

    def _serve() -> None:
        try:
            server.run()
        except BaseException:
            traceback.print_exc()

    thread = threading.Thread(target=_serve, name="anno-server", daemon=True)
    thread.start()

    deadline = time.time() + 25
    while time.time() < deadline and not server.started and thread.is_alive():
        time.sleep(0.05)
    if not server.started:
        raise RuntimeError(
            f"Servern kunde inte starta på {URL}. "
            f"Kontrollera att porten är ledig eller sätt ANNO_EXPLORER_PORT. "
            f"Logg: {USER_DATA_DIR / 'logs' / 'app.log'}"
        )

    print(f"  Server ready at {URL}")
    if not NO_BROWSER:
        threading.Timer(0.8, _open_browser).start()

    # Headless mode for automated tests: no tray icon, just serve.
    if os.environ.get("ANNO_EXPLORER_NO_TRAY", "").strip() == "1":
        while thread.is_alive():
            thread.join(timeout=0.5)
        return 0

    try:
        import pystray
        from PIL import Image

        image = Image.open(RESOURCE_DIR / "assets" / "icon.ico")

        def _on_open(icon, item) -> None:
            _open_browser()

        def _on_quit(icon, item) -> None:
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Quit requested from tray")
            server.should_exit = True
            icon.stop()

        menu = pystray.Menu(
            pystray.MenuItem("Öppna i webbläsaren", _on_open, default=True),
            pystray.MenuItem("Avsluta", _on_quit),
        )
        icon = pystray.Icon("Anno1800SeedExplorer", image, APP_TITLE, menu)
        icon.run()
    except Exception:
        # If the tray is unavailable, keep serving so the browser app keeps working.
        traceback.print_exc()
        while thread.is_alive():
            thread.join(timeout=0.5)
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Stopped")
    return 0


if __name__ == "__main__":
    if FROZEN:
        try:
            raise SystemExit(_run_frozen())
        except SystemExit:
            raise
        except Exception as exc:
            traceback.print_exc()
            from backend.paths import USER_DATA_DIR

            _fatal_box(
                f"{APP_TITLE} kunde inte startas.\n\n{exc}\n\n"
                f"Loggfil: {USER_DATA_DIR / 'logs' / 'app.log'}"
            )
            raise SystemExit(1)
    else:
        _run_dev()
