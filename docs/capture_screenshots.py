"""
Capture the README screenshots of Anno 1800 Map Seed Explorer.

Starts the app against a throw-away data folder (your real collection is never
touched), drives the installed Microsoft Edge / Google Chrome in headless mode
through Playwright and writes PNG files to docs/screenshots/.

Requirements (one-time):
    .venv\\Scripts\\python.exe -m pip install playwright
    (Uses the already installed Edge or Chrome - no browser download needed.)

Usage:
    .venv\\Scripts\\python.exe docs\\capture_screenshots.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "screenshots"
PORT = int(os.environ.get("ANNO_SHOTS_PORT", "8130"))
BASE = f"http://127.0.0.1:{PORT}"
VIEWPORT = {"width": 1600, "height": 1000}

CFG = {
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
}

SAMPLE_COLLECTION = [
    {
        "id": "seed_1707095715_corners",
        "seed": 1707095715,
        "title": "Corners #1 - Max Build Area (Riverless)",
        "rating": 5,
        "tags": ["Beauty Building", "Riverless", "Max Build Area", "Corners"],
        "notes": (
            "Top-ranked completely riverless world in Corners (DLC 12). Four huge starter islands "
            "in the Old World and three large starters just below Crown Falls."
        ),
        "config": CFG,
        "screenshots": [],
        "created_at": 1798100000,
        "updated_at": 1798100000,
    },
    {
        "id": "seed_392667587_corners",
        "seed": 392667587,
        "title": "Corners Elite - Pure Riverless",
        "rating": 5,
        "tags": ["Mega Islands", "Riverless", "Corners"],
        "notes": (
            "Extremely large, even islands in both the Old World and Cape Trelawney. "
            "Great for a long sandbox with huge production blocks."
        ),
        "config": CFG,
        "screenshots": [],
        "created_at": 1798100100,
        "updated_at": 1798100100,
    },
    {
        "id": "seed_1190379521_corners",
        "seed": 1190379521,
        "title": "All-Round Riverless",
        "rating": 4,
        "tags": ["Balanced", "Riverless"],
        "notes": "Top-ranked world completely without rivers in all three regions.",
        "config": CFG,
        "screenshots": [],
        "created_at": 1798100200,
        "updated_at": 1798100200,
    },
]


def wait_for_server(timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/api/meta?lang=en", timeout=1.5) as resp:
                if b"maptypes" in resp.read(400):
                    return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError("The app did not start in time.")


def wait_images(page, selector: str, min_count: int = 1) -> None:
    page.wait_for_function(
        """([sel, min]) => {
            const imgs = [...document.querySelectorAll(sel)];
            return imgs.length >= min && imgs.every((i) => i.complete && i.naturalWidth > 0);
        }""",
        arg=[selector, min_count],
        timeout=90000,
    )


def settle(page, ms: int = 500) -> None:
    page.wait_for_timeout(ms)
    page.evaluate("() => document.fonts && document.fonts.ready")


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright saknas. Kor: .venv\\Scripts\\python.exe -m pip install playwright")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="anno_shots_"))
    (tmp_dir / "collection.json").write_text(
        json.dumps(SAMPLE_COLLECTION, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    env = os.environ.copy()
    env.update(
        {
            "ANNO_EXPLORER_DATA_DIR": str(tmp_dir),
            "ANNO_EXPLORER_PORT": str(PORT),
            "NO_BROWSER": "1",
        }
    )
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "run.py")],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Server started (pid {server.pid}) on {BASE} with temporary data in {tmp_dir}")

    try:
        wait_for_server()
        with sync_playwright() as p:
            browser = None
            for channel in ("msedge", "chrome"):
                try:
                    browser = p.chromium.launch(channel=channel, headless=True)
                    print(f"Using installed browser: {channel}")
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"  {channel} not usable: {exc}")
            if browser is None:
                raise RuntimeError("Neither Microsoft Edge nor Google Chrome could be launched.")

            context = browser.new_context(
                viewport=VIEWPORT,
                device_scale_factor=1,
                locale="en-US",
                color_scheme="dark",
            )
            context.add_init_script("try { localStorage.setItem('anno_explorer_lang', 'en'); } catch (e) {}")
            page = context.new_page()

            # ---------- 1. Gallery ----------
            page.goto(BASE + "/", wait_until="domcontentloaded")
            page.wait_for_selector("#galleryGrid .seed-card", timeout=30000)
            settle(page, 600)
            wait_images(page, "#galleryGrid .seed-card img", 3)
            # Let lazy images in the first row finish and remove any transient toast.
            page.evaluate("() => { document.querySelectorAll('.toast').forEach((t) => t.remove()); window.scrollTo(0, 0); }")
            settle(page, 500)
            page.screenshot(path=str(OUT_DIR / "gallery.png"))
            print("  wrote gallery.png")

            # ---------- 2. Map settings drawer ----------
            page.click("#toggleFiltersBtn")
            settle(page, 700)
            page.screenshot(path=str(OUT_DIR / "filters.png"))
            print("  wrote filters.png")
            page.click("#toggleFiltersBtn")
            settle(page, 500)

            # ---------- 3. Seed detail modal ----------
            page.click("#galleryGrid .seed-card .card-media")
            page.wait_for_selector("#modalRegionStats .rstat-card", timeout=30000)
            settle(page, 600)
            wait_images(page, "#modalMapImage", 1)
            settle(page, 700)
            page.screenshot(path=str(OUT_DIR / "detail.png"))
            print("  wrote detail.png")
            page.click("#modalCloseBtn")
            page.wait_for_timeout(500)

            # ---------- 4. My Collection ----------
            page.click(".nav-tab[data-tab='collection']")
            page.wait_for_selector("#collectionGrid .coll-card", timeout=15000)
            settle(page, 600)
            wait_images(page, "#collectionGrid .coll-card img", 2)
            settle(page, 500)
            page.screenshot(path=str(OUT_DIR / "collection.png"))
            print("  wrote collection.png")

            context.close()
            browser.close()
    finally:
        try:
            server.terminate()
            server.wait(timeout=8)
        except Exception:  # noqa: BLE001
            server.kill()
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("Done. Screenshots are in", OUT_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
