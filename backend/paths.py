"""
Central path + version resolution for dev mode and the frozen (PyInstaller) build.

- RESOURCE_DIR: read-only application files (frontend, seedfinder_data, bundled assets).
  In dev this is the project root; in a frozen build it is PyInstaller's ``_MEIPASS``
  (the ``_internal`` folder for a onedir build).
- USER_DATA_DIR: writable user data (collection, screenshots, map cache, logs).
  * ANNO_EXPLORER_DATA_DIR overrides everything (handy for tests).
  * Portable mode: a ``portable.flag`` file next to the exe -> ``<exe dir>/user_data``.
  * Installed build: ``%LOCALAPPDATA%\\Anno1800SeedExplorer\\user_data`` so the
    collection survives upgrades and uninstall/reinstall.
  * Dev mode: ``<project>/user_data``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Anno1800SeedExplorer"
APP_TITLE = "Anno 1800 Map Seed Explorer"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _resource_dir() -> Path:
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


RESOURCE_DIR = _resource_dir()


def _user_data_dir() -> Path:
    override = os.environ.get("ANNO_EXPLORER_DATA_DIR", "").strip()
    if override:
        return Path(override)
    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / "portable.flag").exists():
            return exe_dir / "user_data"
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if local:
            return Path(local) / APP_NAME / "user_data"
        return Path.home() / f".{APP_NAME}" / "user_data"
    return RESOURCE_DIR / "user_data"


USER_DATA_DIR = _user_data_dir()
CACHE_DIR = USER_DATA_DIR / "cache"
SCREENSHOTS_DIR = USER_DATA_DIR / "screenshots"
COLLECTION_FILE = USER_DATA_DIR / "collection.json"


def _read_version() -> str:
    try:
        return (RESOURCE_DIR / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


APP_VERSION = _read_version()
