"""
FastAPI web server for Anno 1800 Map Seed Explorer & Gallery.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .engine import DATA_DIR, FAMOUS_SEEDS, MAPTYPES, SIZES, MapConfig, analyze_seed, find_seeds_fast
from .i18n import GAMEMODE_LABELS, api_error, famous_seed_text, normalize_lang
from .paths import APP_VERSION, RESOURCE_DIR
from .renderer import render_cached_png
from .storage import (
    SCREENSHOTS_DIR,
    add_screenshot,
    delete_collection_item,
    list_collection,
    remove_screenshot,
    upsert_collection_item,
)

FRONTEND_DIR = RESOURCE_DIR / "frontend"

app = FastAPI(title="Anno 1800 Map Seed Explorer", version=APP_VERSION)


class CollectionUpsertRequest(BaseModel):
    id: str | None = None
    seed: int
    title: str = ""
    rating: int = 5
    tags: list[str] = Field(default_factory=list)
    notes: str = ""
    config: dict[str, Any] = Field(default_factory=dict)


def _make_cfg(
    maptype: str,
    mapsize: str,
    islandsize: str,
    difficulty: str,
    gamemode: str,
    dlc12: bool,
    oldworldnpcs: int,
    oldworldpirate: int,
    newworldnpcs: int,
    newworldpirate: int,
) -> MapConfig:
    return MapConfig(
        maptype=maptype,
        mapsize=mapsize,
        islandsize=islandsize,
        difficulty=difficulty,
        gamemode=gamemode,
        dlc12=dlc12,
        oldworldnpcs=oldworldnpcs,
        oldworldpirate=oldworldpirate,
        newworldnpcs=newworldnpcs,
        newworldpirate=newworldpirate,
    ).normalized()


@app.get("/api/meta")
def get_meta(lang: str = "sv") -> dict[str, Any]:
    lang = normalize_lang(lang)
    famous = []
    for entry in FAMOUS_SEEDS:
        label, note = famous_seed_text(entry, lang)
        famous.append({**entry, "label": label, "note": note})
    return {
        "lang": lang,
        "maptypes": MAPTYPES,
        "sizes": SIZES,
        "difficulties": ["Normal", "Hard"],
        "gamemodes": [{"id": gid, "label": label} for gid, label in GAMEMODE_LABELS[lang].items()],
        "famous_seeds": famous,
    }


@app.get("/api/gallery")
def api_gallery(
    mode: str = Query("top", pattern="^(top|random|famous)$"),
    maptype: str = "Corners",
    mapsize: str = "Large",
    islandsize: str = "Large",
    difficulty: str = "Normal",
    gamemode: str = "SandboxSingleplayer",
    dlc12: bool = True,
    oldworldnpcs: int = 2,
    oldworldpirate: int = 1,
    newworldnpcs: int = 1,
    newworldpirate: int = 1,
    no_rivers_old: bool = True,
    no_rivers_new: bool = True,
    limit: int = 12,
    page: int = 1,
    salt: int | None = None,
    lang: str = "sv",
) -> dict[str, Any]:
    cfg = _make_cfg(
        maptype, mapsize, islandsize, difficulty, gamemode, dlc12,
        oldworldnpcs, oldworldpirate, newworldnpcs, newworldpirate,
    )
    return find_seeds_fast(
        cfg=cfg,
        mode=mode,
        no_rivers_old=no_rivers_old,
        no_rivers_new=no_rivers_new,
        limit=limit,
        page=page,
        random_salt=salt,
        lang=normalize_lang(lang),
    )


@app.get("/api/seed/{seed}")
def api_seed_detail(
    seed: int,
    maptype: str = "Corners",
    mapsize: str = "Large",
    islandsize: str = "Large",
    difficulty: str = "Normal",
    gamemode: str = "SandboxSingleplayer",
    dlc12: bool = True,
    oldworldnpcs: int = 2,
    oldworldpirate: int = 1,
    newworldnpcs: int = 1,
    newworldpirate: int = 1,
    lang: str = "sv",
) -> dict[str, Any]:
    lang = normalize_lang(lang)
    if seed < 0 or seed > 2147483647:
        raise HTTPException(status_code=400, detail=api_error("seed_range", lang))
    cfg = _make_cfg(
        maptype, mapsize, islandsize, difficulty, gamemode, dlc12,
        oldworldnpcs, oldworldpirate, newworldnpcs, newworldpirate,
    )
    return analyze_seed(seed, cfg, lang=lang)


@app.get("/api/render/{region}/{seed}.png")
def api_render_map(
    region: str,
    seed: int,
    size: int = 380,
    view: str = "diamond",
    labels: bool = True,
    maptype: str = "Corners",
    mapsize: str = "Large",
    islandsize: str = "Large",
    difficulty: str = "Normal",
    gamemode: str = "SandboxSingleplayer",
    dlc12: bool = True,
    oldworldnpcs: int = 2,
    oldworldpirate: int = 1,
    newworldnpcs: int = 1,
    newworldpirate: int = 1,
    lang: str = "sv",
) -> Response:
    lang = normalize_lang(lang)
    if seed < 0 or seed > 2147483647:
        raise HTTPException(status_code=400, detail=api_error("invalid_seed", lang))
    if region not in ("triptych", "old", "cape", "new"):
        raise HTTPException(status_code=400, detail=api_error("invalid_region", lang))

    cfg = _make_cfg(
        maptype, mapsize, islandsize, difficulty, gamemode, dlc12,
        oldworldnpcs, oldworldpirate, newworldnpcs, newworldpirate,
    )
    png_bytes = render_cached_png(
        seed=seed,
        cfg=cfg,
        region=region,
        size_px=size,
        view=view,
        show_labels=labels,
        lang=lang,
    )
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/api/collection")
def api_get_collection(lang: str = "sv") -> dict[str, Any]:
    lang = normalize_lang(lang)
    items = list_collection()
    enriched = []
    for entry in items:
        c = entry.get("config") or {}
        cfg = _make_cfg(
            c.get("maptype", "Corners"),
            c.get("mapsize", "Large"),
            c.get("islandsize", "Large"),
            c.get("difficulty", "Normal"),
            c.get("gamemode", "SandboxSingleplayer"),
            bool(c.get("dlc12", True)),
            int(c.get("oldworldnpcs", 2)),
            int(c.get("oldworldpirate", 1)),
            int(c.get("newworldnpcs", 1)),
            int(c.get("newworldpirate", 1)),
        )
        analysis = analyze_seed(int(entry["seed"]), cfg, lang=lang)
        enriched.append({**entry, "analysis": analysis})
    return {"items": enriched}


@app.post("/api/collection")
def api_save_collection(req: CollectionUpsertRequest, lang: str = "sv") -> dict[str, Any]:
    lang = normalize_lang(lang)
    try:
        saved = upsert_collection_item(req.model_dump())
        return {"ok": True, "item": saved}
    except ValueError:
        raise HTTPException(status_code=400, detail=api_error("invalid_seed_number", lang))


@app.delete("/api/collection/{entry_id}")
def api_delete_collection(entry_id: str, lang: str = "sv") -> dict[str, Any]:
    deleted = delete_collection_item(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=api_error("collection_not_found", lang))
    return {"ok": True}


@app.post("/api/collection/{entry_id}/screenshots")
async def api_upload_screenshot(entry_id: str, file: UploadFile = File(...), lang: str = "sv") -> dict[str, Any]:
    lang = normalize_lang(lang)
    raw = await file.read()
    if not raw or len(raw) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail=api_error("file_empty_or_large", lang))
    ext = Path(file.filename or "screenshot.png").suffix or ".png"
    try:
        updated = add_screenshot(entry_id, raw, ext=ext)
        return {"ok": True, "item": updated}
    except KeyError:
        raise HTTPException(status_code=404, detail=api_error("collection_not_found", lang))


@app.delete("/api/collection/{entry_id}/screenshots/{filename}")
def api_remove_screenshot(entry_id: str, filename: str, lang: str = "sv") -> dict[str, Any]:
    lang = normalize_lang(lang)
    try:
        updated = remove_screenshot(entry_id, filename)
        return {"ok": True, "item": updated}
    except KeyError:
        raise HTTPException(status_code=404, detail=api_error("collection_not_found", lang))


# Mount static assets
app.mount("/screenshots", StaticFiles(directory=str(SCREENSHOTS_DIR)), name="screenshots")
app.mount("/pics", StaticFiles(directory=str(DATA_DIR / "pics")), name="pics")
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))
