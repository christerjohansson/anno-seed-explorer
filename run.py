"""
Start the Anno 1800 Map Seed Explorer web app locally.

Usage:
    .venv\\Scripts\\python.exe run.py            (opens browser automatically)
    set NO_BROWSER=1 && .venv\\Scripts\\python.exe run.py
"""

from __future__ import annotations

import os
import threading
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = int(os.environ.get("ANNO_EXPLORER_PORT", "8000"))
URL = f"http://{HOST}:{PORT}"


def _open_browser() -> None:
    try:
        webbrowser.open(URL)
    except Exception:
        pass


if __name__ == "__main__":
    print("=" * 62)
    print("  Anno 1800 Map Seed Explorer")
    print(f"  Oppna i webblasaren: {URL}")
    print("  Stang fonstret eller tryck Ctrl+C for att avsluta.")
    print("=" * 62)
    if os.environ.get("NO_BROWSER", "").strip() not in ("1", "true", "True"):
        threading.Timer(1.4, _open_browser).start()
    uvicorn.run("backend.app:app", host=HOST, port=PORT, log_level="info", reload=False)
