"""
Local storage for the user's personal Anno 1800 Seed Collection ("Min Samling"),
including tags, star ratings, fertility/trade notes, and pasted/uploaded in-game screenshots.
"""

from __future__ import annotations

import json
import secrets
import threading
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
USER_DATA_DIR = BASE_DIR / "user_data"
SCREENSHOTS_DIR = USER_DATA_DIR / "screenshots"
COLLECTION_FILE = USER_DATA_DIR / "collection.json"

USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

_STORAGE_LOCK = threading.Lock()


def _read_raw() -> list[dict[str, Any]]:
    if not COLLECTION_FILE.exists():
        # Seed with one helpful starter bookmark so the user sees how "Min Samling" works
        starter = [
            {
                "id": "seed_1707095715_corners",
                "seed": 1707095715,
                "title": "Corners #1 – Maximal byggyta & helt flodfri",
                "rating": 5,
                "tags": ["Beauty Building", "Flodfri", "Max Byggyta", "Corners"],
                "notes": "Högst rankade flodfria världen i Corners (DLC 12). Fyra enorma startöar (L7, L10, L12, L13) i Gamla världen och tre stora startöar precis nedanför Crown Falls.",
                "config": {
                    "maptype": "Corners",
                    "mapsize": "Large",
                    "islandsize": "Large",
                    "difficulty": "Normal",
                    "gamemode": "SandboxSingleplayer",
                    "dlc12": True,
                    "oldworldnpcs": 2,
                    "oldworldpirate": 1,
                    "newworldnpcs": 1,
                    "newworldpirate": 1,
                },
                "screenshots": [],
                "created_at": int(time.time()),
                "updated_at": int(time.time()),
            }
        ]
        COLLECTION_FILE.write_text(json.dumps(starter, indent=2, ensure_ascii=False), encoding="utf-8")
        return starter

    try:
        data = json.loads(COLLECTION_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_raw(items: list[dict[str, Any]]) -> None:
    tmp = COLLECTION_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(COLLECTION_FILE)


def list_collection() -> list[dict[str, Any]]:
    with _STORAGE_LOCK:
        items = _read_raw()
    return sorted(items, key=lambda x: (-int(x.get("rating", 0)), -int(x.get("updated_at", 0))))


def upsert_collection_item(payload: dict[str, Any]) -> dict[str, Any]:
    seed = int(payload["seed"])
    if seed < 0 or seed > 2147483647:
        raise ValueError("Ogiltigt seed-nummer.")

    cfg = payload.get("config") or {}
    maptype = str(cfg.get("maptype", "Corners"))
    entry_id = str(payload.get("id") or f"seed_{seed}_{maptype.lower()}")
    now = int(time.time())

    with _STORAGE_LOCK:
        items = _read_raw()
        existing = next((x for x in items if x.get("id") == entry_id), None)

        if existing:
            existing["seed"] = seed
            existing["title"] = str(payload.get("title", existing.get("title", f"Seed {seed}"))).strip() or f"Seed {seed}"
            existing["rating"] = max(1, min(5, int(payload.get("rating", existing.get("rating", 5)))))
            existing["tags"] = [str(t).strip() for t in payload.get("tags", existing.get("tags", [])) if str(t).strip()]
            existing["notes"] = str(payload.get("notes", existing.get("notes", "")))
            if cfg:
                existing["config"] = cfg
            existing["updated_at"] = now
            saved = existing
        else:
            saved = {
                "id": entry_id,
                "seed": seed,
                "title": str(payload.get("title", "")).strip() or f"Seed {seed} ({maptype})",
                "rating": max(1, min(5, int(payload.get("rating", 5)))),
                "tags": [str(t).strip() for t in payload.get("tags", []) if str(t).strip()],
                "notes": str(payload.get("notes", "")),
                "config": cfg,
                "screenshots": [],
                "created_at": now,
                "updated_at": now,
            }
            items.append(saved)

        _write_raw(items)
        return saved


def delete_collection_item(entry_id: str) -> bool:
    with _STORAGE_LOCK:
        items = _read_raw()
        target = next((x for x in items if x.get("id") == entry_id), None)
        if not target:
            return False
        for fn in target.get("screenshots", []):
            fp = SCREENSHOTS_DIR / fn
            if fp.exists():
                try:
                    fp.unlink()
                except Exception:
                    pass
        items = [x for x in items if x.get("id") != entry_id]
        _write_raw(items)
        return True


def add_screenshot(entry_id: str, raw_bytes: bytes, ext: str = ".png") -> dict[str, Any]:
    ext = ext.lower() if ext.lower() in (".png", ".jpg", ".jpeg", ".webp") else ".png"
    fname = f"{entry_id}_{int(time.time())}_{secrets.token_hex(3)}{ext}"
    out_path = SCREENSHOTS_DIR / fname
    out_path.write_bytes(raw_bytes)

    with _STORAGE_LOCK:
        items = _read_raw()
        target = next((x for x in items if x.get("id") == entry_id), None)
        if not target:
            out_path.unlink(missing_ok=True)
            raise KeyError("Hittade inte sparat seed.")
        shots = list(target.get("screenshots", []))
        shots.append(fname)
        target["screenshots"] = shots
        target["updated_at"] = int(time.time())
        _write_raw(items)
        return target


def remove_screenshot(entry_id: str, filename: str) -> dict[str, Any]:
    safe_name = Path(filename).name
    with _STORAGE_LOCK:
        items = _read_raw()
        target = next((x for x in items if x.get("id") == entry_id), None)
        if not target:
            raise KeyError("Hittade inte sparat seed.")
        target["screenshots"] = [s for s in target.get("screenshots", []) if s != safe_name]
        target["updated_at"] = int(time.time())
        _write_raw(items)

    fp = SCREENSHOTS_DIR / safe_name
    if fp.exists():
        try:
            fp.unlink()
        except Exception:
            pass
    return target
