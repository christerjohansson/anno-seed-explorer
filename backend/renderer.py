"""
High-craft Pillow Cartographic Renderer for Anno 1800 Map Seeds.
Renders Old World, Cape Trelawney (with Crown Falls), and New World (with Manola)
in either Diamond (45° in-game minimap orientation) or Square view, plus a 3-region Triptych banner.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from .engine import DATA_DIR, MapConfig, analyze_seed
from .i18n import COMPASS, normalize_lang, region_title

BASE_DIR = Path(__file__).resolve().parent.parent
PICS_DIR = DATA_DIR / "pics"
CACHE_DIR = BASE_DIR / "user_data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# In the game's map templates 1 tile = 1 pixel of the island pictures in pics/.
# (Each picture is the island's ActiveMapRect padded by ~64 px on every side.)
ISLAND_META_PATH = Path(__file__).resolve().parent / "island_meta.json"


@lru_cache(maxsize=1)
def _load_island_meta() -> dict[str, list[int]]:
    """Game data from each island's .a7minfo: name -> [MapSize, x0, y0, x1, y1]."""
    try:
        return json.loads(ISLAND_META_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _island_placement(item: dict[str, Any], sprite: Image.Image) -> tuple[float, float, float, float]:
    """Return (left, top, width, height) of an island sprite in world/tile units.

    Anno 1800 map templates store every island slot as the TOP-LEFT corner of the
    island's MapSize x MapSize box (not its center). The island's ActiveMapRect is
    rotated with the box and the picture is padded around it, so the sprite's
    top-left is at slot + rotated ActiveMapRect top-left - padding.
    """
    name = str(item.get("pic", "")).rsplit(".", 1)[0]
    meta = _load_island_meta().get(name)
    rot = int(item.get("rotation", 0)) % 4
    if meta:
        ms, x0, y0, x1, y1 = meta
        if rot == 0:
            rx0, ry0, rx1, ry1 = x0, y0, x1, y1
        elif rot == 1:  # 90 deg CCW (same direction as PIL rotate(90))
            rx0, ry0, rx1, ry1 = y0, ms - x1, y1, ms - x0
        elif rot == 2:
            rx0, ry0, rx1, ry1 = ms - x1, ms - y1, ms - x0, ms - y0
        else:
            rx0, ry0, rx1, ry1 = ms - y1, x0, ms - y0, x1
        pad_x = (sprite.width - (x1 - x0)) / 2.0
        pad_y = (sprite.height - (y1 - y0)) / 2.0
        if rot in (1, 3):
            pad_x, pad_y = pad_y, pad_x
        return (
            item["x"] + rx0 - pad_x,
            item["y"] + ry0 - pad_y,
            float(rx1 - rx0 + 2 * pad_x),
            float(ry1 - ry0 + 2 * pad_y),
        )
    # Fallback for unknown pictures: centre the sprite inside the slot's size-class box
    box = 192 if item.get("sz", 0) == 0 else (320 if item.get("sz") == 1 else 384)
    w, h = float(sprite.width), float(sprite.height)
    return (item["x"] + (box - w) / 2.0, item["y"] + (box - h) / 2.0, w, h)

# Fonts
def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


@lru_cache(maxsize=256)
def _load_sprite(filename: str) -> Image.Image | None:
    path = PICS_DIR / filename
    if not path.exists():
        return None
    return Image.open(path).convert("RGBA")


@lru_cache(maxsize=64)
def _get_portrait_medallion(filename: str, diameter: int, role: str) -> Image.Image:
    """Create a crisp circular framed NPC portrait medallion."""
    im = _load_sprite(filename)
    size = diameter
    out = Image.new("RGBA", (size + 8, size + 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(out)

    # Outer drop shadow
    draw.ellipse((2, 3, size + 6, size + 7), fill=(0, 0, 0, 175))

    # Backing circle
    bg_col = (65, 22, 24, 245) if role == "pirate" else (20, 44, 62, 245)
    border_col = (224, 82, 74, 255) if role == "pirate" else (218, 178, 104, 255)
    draw.ellipse((3, 3, size + 5, size + 5), fill=bg_col)

    if im is not None:
        portrait = im.resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((1, 1, size - 2, size - 2), fill=255)
        cropped = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        cropped.paste(portrait, (0, 0), mask)
        out.alpha_composite(cropped, (4, 4))

    # Crisp double brass/crimson ring
    draw = ImageDraw.Draw(out)
    draw.ellipse((3, 3, size + 5, size + 5), outline=border_col, width=max(2, size // 16))
    draw.ellipse((5, 5, size + 3, size + 3), outline=(255, 242, 204, 90), width=1)
    return out


@lru_cache(maxsize=32)
def _make_ocean_square(px_size: int, region_key: str) -> Image.Image:
    """Create a rich nautical ocean background texture with subtle radial lighting & grid."""
    y_idx, x_idx = np.ogrid[:px_size, :px_size]
    cx, cy = px_size * 0.5, px_size * 0.5
    dist = np.sqrt((x_idx - cx) ** 2 + (y_idx - cy) ** 2) / (px_size * 0.72)
    dist = np.clip(dist, 0.0, 1.15)

    # Slightly warmer tropical turquoise in New World, classic North Atlantic teal in Old World/Cape
    if region_key == "new":
        c_center = np.array([24.0, 82.0, 102.0])
        c_edge = np.array([11.0, 39.0, 56.0])
    elif region_key == "cape":
        c_center = np.array([24.0, 74.0, 100.0])
        c_edge = np.array([11.0, 35.0, 54.0])
    else:
        c_center = np.array([22.0, 68.0, 96.0])
        c_edge = np.array([10.0, 32.0, 50.0])

    t = (dist ** 1.35)[..., None]
    rgb = np.clip(c_center * (1.0 - t) + c_edge * t, 0, 255).astype(np.uint8)
    alpha = np.full((px_size, px_size, 1), 255, dtype=np.uint8)
    rgba = np.concatenate([rgb, alpha], axis=-1)
    img = Image.fromarray(rgba, mode="RGBA")

    # Subtle cartographic graticule lines
    draw = ImageDraw.Draw(img)
    step = px_size // 8
    grid_col = (212, 180, 118, 22)
    for k in range(1, 8):
        p = k * step
        draw.line([(p, 0), (p, px_size)], fill=grid_col, width=1)
        draw.line([(0, p), (px_size, p)], fill=grid_col, width=1)

    # Outer brass map border on the water square
    draw.rectangle((1, 1, px_size - 2, px_size - 2), outline=(206, 169, 98, 120), width=2)
    return img


def _rotate_point_ccw45(px: float, py: float, side: int, expanded_side: int) -> tuple[float, float]:
    """Map (px, py) on a [0..side] square to coordinates after `.rotate(45, expand=True)`."""
    cx = side / 2.0
    cy = side / 2.0
    dx = px - cx
    dy = py - cy
    # PIL .rotate(45) rotates image counter-clockwise by 45° around center
    angle = -math.pi / 4.0
    rx = dx * math.cos(angle) - dy * math.sin(angle)
    ry = dx * math.sin(angle) + dy * math.cos(angle)
    nc = expanded_side / 2.0
    return nc + rx, nc + ry


def _chart_header_texts(region_data: dict[str, Any], lang: str) -> tuple[str, str]:
    """Localized (title, subtitle) for the cartographic header plaque."""
    lang = normalize_lang(lang)
    title = region_title(region_data["key"], lang) if region_data.get("key") in ("old", "cape", "new") else str(region_data["title"])
    tiles = int(region_data["tiles"])
    rivers = int(region_data["rivers"])
    cnt = region_data["counts"]
    if lang == "en":
        tiles_txt = f"{tiles:,}"
        river_txt = "No rivers" if rivers == 0 else f"{rivers} river{'s' if rivers != 1 else ''}"
        subtitle = (
            f"{cnt['large']} Large · {cnt['medium']} Medium · {cnt['small']} Small  |  "
            f"{tiles_txt} tiles  |  {river_txt}"
        )
    else:
        tiles_txt = f"{tiles:,}".replace(",", " ")
        river_txt = "Flodfri" if rivers == 0 else f"{rivers} flod{'er' if rivers != 1 else ''}"
        subtitle = (
            f"{cnt['large']} Stora · {cnt['medium']} Medel · {cnt['small']} Små  |  "
            f"{tiles_txt} rutor  |  {river_txt}"
        )
    return title.upper(), subtitle


def render_region_image(
    region_data: dict[str, Any],
    size_px: int = 800,
    view: str = "diamond",
    show_labels: bool = True,
    include_header: bool = True,
    lang: str = "sv",
) -> Image.Image:
    """
    Render a single region ('old', 'cape', or 'new') as a rich PIL RGBA Image.
    - view='diamond': 45° CCW rotated diamond matching Anno 1800's in-game minimap (North/Crown Falls/Manola at top!)
    - view='square': Unrotated square coordinate grid
    """
    lang = normalize_lang(lang)
    bounds = region_data["bounds"]
    world_w = float(bounds["width"])
    world_h = float(bounds["height"])

    # If diamond, render inner square so its diagonal fits cleanly inside size_px
    if view == "diamond":
        margin = int(size_px * (0.092 if include_header else 0.045))
        usable = size_px - 2 * margin
        sq_px = max(128, int(usable / math.sqrt(2.0)))
    else:
        margin = int(size_px * (0.080 if include_header else 0.035))
        sq_px = max(128, size_px - 2 * margin)

    scale = sq_px / world_w
    square = _make_ocean_square(sq_px, region_data["key"]).copy()

    # Playable area subtle inner frame
    playable = bounds.get("playable")
    if playable:
        x0, y0, x1, y1 = playable
        px0 = x0 * scale
        px1 = x1 * scale
        py0 = (world_h - y1) * scale
        py1 = (world_h - y0) * scale
        pdraw = ImageDraw.Draw(square)
        pdraw.rectangle((px0, py0, px1, py1), outline=(218, 182, 110, 48), width=1)

    # 1) Draw Continental Landmass (Crown Falls or Manola) if present
    continental = region_data.get("continental")
    continental_marker: tuple[float, float, str] | None = None
    if continental:
        csprite = _load_sprite(continental["pic"])
        if csprite is not None:
            rot_deg = int(continental.get("rotation_ccw_deg", 0))
            if rot_deg:
                csprite = csprite.rotate(rot_deg, expand=True)
            cw = max(1, int(round(csprite.width * scale)))
            ch = max(1, int(round(csprite.height * scale)))
            cimg = csprite.resize((cw, ch), Image.Resampling.LANCZOS)
            cx_px = continental["x"] * scale
            cy_px = (world_h - continental["y"]) * scale
            paste_x = int(round(cx_px - cw / 2))
            paste_y = int(round(cy_px - ch / 2))
            # Clip safely onto square
            tmp = Image.new("RGBA", (sq_px, sq_px), (0, 0, 0, 0))
            tmp.paste(cimg, (paste_x, paste_y))
            square = Image.alpha_composite(square, tmp)
            continental_marker = (cx_px, cy_px, continental["name"])

    # 2) Draw all islands & NPC island bases (rotated)
    overlay_markers: list[dict[str, Any]] = []
    island_layer = Image.new("RGBA", (sq_px, sq_px), (0, 0, 0, 0))

    for item in region_data["items"]:
        sprite = _load_sprite(item["pic"])
        rot = int(item["rotation"]) % 4
        if sprite is not None:
            rot_sprite = sprite.rotate(90 * rot, expand=True) if rot else sprite
            wl, wt, ww, wh = _island_placement(item, sprite)
            iw = max(1, int(round(ww * scale)))
            ih = max(1, int(round(wh * scale)))
            resized = rot_sprite.resize((iw, ih), Image.Resampling.LANCZOS)
            ix = int(round(wl * scale))
            iy = int(round((world_h - (wt + wh)) * scale))
            # Composite onto island_layer (handles overlapping coastal halos smoothly!)
            patch = Image.new("RGBA", (sq_px, sq_px), (0, 0, 0, 0))
            patch.paste(resized, (ix, iy))
            island_layer = Image.alpha_composite(island_layer, patch)
            cx_px = (wl + ww / 2.0) * scale
            cy_px = (world_h - (wt + wh / 2.0)) * scale
        else:
            cx_px = item["x"] * scale
            cy_px = (world_h - item["y"]) * scale

        overlay_markers.append(
            {
                "px": cx_px,
                "py": cy_px,
                "item": item,
            }
        )

    square = Image.alpha_composite(square, island_layer)

    # 3) Compose onto final framed parchment/dark-slate chart canvas
    canvas = Image.new("RGBA", (size_px, size_px), (11, 21, 31, 255))
    cdraw = ImageDraw.Draw(canvas)

    # Subtle outer vignette background
    cdraw.rectangle((0, 0, size_px - 1, size_px - 1), fill=(10, 20, 30, 255), outline=(176, 140, 79, 180), width=2)
    cdraw.rectangle((5, 5, size_px - 6, size_px - 6), outline=(176, 140, 79, 65), width=1)

    top_shift = int(size_px * 0.038) if include_header else 0

    if view == "diamond":
        rotated_map = square.rotate(45, expand=True, resample=Image.Resampling.BICUBIC)
        exp_side = rotated_map.width
        ox = (size_px - exp_side) // 2
        oy = (size_px - exp_side) // 2 + top_shift

        # Subtle drop shadow behind diamond
        diamond_cx = ox + exp_side // 2
        diamond_cy = oy + exp_side // 2
        half_d = int(sq_px * math.sqrt(2) / 2)
        pts = [
            (diamond_cx, diamond_cy - half_d),
            (diamond_cx + half_d, diamond_cy),
            (diamond_cx, diamond_cy + half_d),
            (diamond_cx - half_d, diamond_cy),
        ]
        cdraw.polygon([(x, y + 4) for x, y in pts], fill=(0, 0, 0, 130))
        canvas.alpha_composite(rotated_map, (ox, oy))
        cdraw = ImageDraw.Draw(canvas)
        cdraw.polygon(pts, outline=(212, 175, 102, 190), width=2)

        # Compass rose cardinal letters around diamond
        if size_px >= 360:
            cfont = _load_font(max(11, size_px // 52), bold=True)
            compass_col = (218, 182, 110, 190)
            cardinals = COMPASS[lang]
            cdraw.text((diamond_cx, max(12, diamond_cy - half_d - 12)), cardinals["N"], fill=compass_col, font=cfont, anchor="mm")
            cdraw.text((min(size_px - 12, diamond_cx + half_d + 13), diamond_cy), cardinals["E"], fill=compass_col, font=cfont, anchor="mm")
            cdraw.text((diamond_cx, min(size_px - 12, diamond_cy + half_d + 13)), cardinals["S"], fill=compass_col, font=cfont, anchor="mm")
            cdraw.text((max(12, diamond_cx - half_d - 13), diamond_cy), cardinals["W"], fill=compass_col, font=cfont, anchor="mm")

        def transform_pt(px: float, py: float) -> tuple[float, float]:
            rx, ry = _rotate_point_ccw45(px, py, sq_px, exp_side)
            return ox + rx, oy + ry

    else:
        ox = (size_px - sq_px) // 2
        oy = (size_px - sq_px) // 2 + top_shift
        canvas.alpha_composite(square, (ox, oy))
        cdraw = ImageDraw.Draw(canvas)

        def transform_pt(px: float, py: float) -> tuple[float, float]:
            return ox + px, oy + py

    # 4) Draw upright NPC Portrait Medallions & Crisp Island Badges
    medallion_d = max(22, int(size_px * 0.058))
    font_label = _load_font(max(10, int(size_px * 0.019)), bold=True)
    font_cont = _load_font(max(11, int(size_px * 0.022)), bold=True)

    if continental_marker and show_labels:
        tx, ty = transform_pt(continental_marker[0], continental_marker[1])
        cname = continental_marker[2].upper()
        _draw_pill_label(
            canvas,
            tx,
            ty,
            cname,
            font_cont,
            bg=(26, 20, 12, 210),
            fg=(245, 213, 138, 255),
            border=(218, 178, 104, 230),
            star=True,
        )

    for marker in overlay_markers:
        tx, ty = transform_pt(marker["px"], marker["py"])
        item = marker["item"]

        if item["kind"] in ("trader", "pirate"):
            med = _get_portrait_medallion(item["portrait"], medallion_d, item["kind"])
            mx = int(round(tx - med.width / 2))
            my = int(round(ty - med.height / 2))
            # Safe paste via alpha_composite crop
            _safe_alpha_paste(canvas, med, mx, my)
            if show_labels and size_px >= 620:
                short_npc = item["name"].split()[-1]
                if "Archibald" in item["name"]:
                    short_npc = "Archibald"
                elif "Isabel" in item["name"]:
                    short_npc = "Isabel"
                elif "Kahina" in item["name"]:
                    short_npc = "Kahina"
                elif "Eli" in item["name"]:
                    short_npc = "Eli"
                elif "Anne" in item["name"]:
                    short_npc = "Anne Harlow"
                elif "Fortune" in item["name"]:
                    short_npc = "La Fortune"
                fg_c = (255, 175, 170, 255) if item["kind"] == "pirate" else (246, 224, 172, 255)
                bd_c = (210, 75, 68, 220) if item["kind"] == "pirate" else (204, 168, 98, 210)
                _draw_pill_label(
                    canvas,
                    tx,
                    ty + medallion_d * 0.66,
                    short_npc,
                    _load_font(max(9, int(size_px * 0.0155)), bold=True),
                    bg=(14, 22, 32, 215),
                    fg=fg_c,
                    border=bd_c,
                )
        else:
            if not show_labels:
                continue
            # On small thumbnails, only label Large & Medium islands to keep chart clean
            if size_px < 460 and item["sz"] == 0:
                continue

            code = item["code"]
            is_river = item["has_river"]
            is_starter = item["is_starter"]

            if size_px >= 650 and item["sz"] >= 1:
                k_tiles = f"{item['tiles'] / 1000:.1f}k"
                text = f"{code} · {k_tiles}"
            else:
                text = code

            if is_river:
                bg = (18, 44, 68, 200)
                fg = (158, 222, 255, 255)
                border = (86, 176, 232, 220)
            elif item["sz"] == 2:
                bg = (22, 28, 18, 198)
                fg = (247, 226, 172, 255)
                border = (214, 176, 102, 225)
            elif item["sz"] == 1:
                bg = (16, 26, 34, 188)
                fg = (222, 228, 232, 255)
                border = (145, 162, 176, 180)
            else:
                bg = (14, 22, 30, 170)
                fg = (186, 198, 208, 240)
                border = (110, 128, 142, 140)

            _draw_pill_label(
                canvas,
                tx,
                ty,
                text,
                font_label,
                bg=bg,
                fg=fg,
                border=border,
                star=is_starter,
            )

    # 5) Optional cartographic header plaque
    if include_header:
        cdraw = ImageDraw.Draw(canvas)
        title_font = _load_font(max(12, int(size_px * 0.026)), bold=True)
        sub_font = _load_font(max(10, int(size_px * 0.018)), bold=False)
        title, subtitle = _chart_header_texts(region_data, lang)

        cdraw.text((16, 12), title, fill=(238, 204, 134, 255), font=title_font)
        if size_px >= 420:
            cdraw.text((size_px - 16, 15), subtitle, fill=(176, 194, 208, 235), font=sub_font, anchor="ra")

    return canvas


def render_triptych_image(
    analysis: dict[str, Any],
    panel_size: int = 340,
    view: str = "diamond",
    show_labels: bool = True,
    lang: str = "sv",
) -> Image.Image:
    """Render all 3 regions (Old World | Cape Trelawney | New World) side-by-side for gallery cards."""
    gap = 6
    total_w = panel_size * 3 + gap * 2
    total_h = panel_size
    banner = Image.new("RGBA", (total_w, total_h), (8, 15, 23, 255))

    for idx, rkey in enumerate(("old", "cape", "new")):
        panel = render_region_image(
            analysis["regions"][rkey],
            size_px=panel_size,
            view=view,
            show_labels=show_labels,
            include_header=True,
            lang=lang,
        )
        banner.paste(panel, (idx * (panel_size + gap), 0))

    return banner


def _safe_alpha_paste(canvas: Image.Image, patch: Image.Image, x: int, y: int) -> None:
    cw, ch = canvas.size
    pw, ph = patch.size
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(cw, x + pw)
    y1 = min(ch, y + ph)
    if x1 <= x0 or y1 <= y0:
        return
    sub = patch.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    canvas.alpha_composite(sub, (x0, y0))


def _draw_star_polygon(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_outer: float, fill: tuple[int, int, int, int]) -> None:
    pts: list[tuple[float, float]] = []
    r_inner = r_outer * 0.42
    for i in range(10):
        ang = -math.pi / 2 + i * (math.pi / 5)
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill)


def _draw_pill_label(
    canvas: Image.Image,
    cx: float,
    cy: float,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    bg: tuple[int, int, int, int],
    fg: tuple[int, int, int, int],
    border: tuple[int, int, int, int],
    star: bool = False,
) -> None:
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x = max(6, tw // 8)
    pad_y = 3
    star_space = int(th * 1.15) if star else 0
    w = tw + pad_x * 2 + star_space
    h = th + pad_y * 2 + 2

    patch = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(patch)
    radius = max(4, h // 2)
    pdraw.rounded_rectangle((1, 2, w + 1, h + 2), radius=radius, fill=(0, 0, 0, 110))
    pdraw.rounded_rectangle((1, 1, w + 1, h + 1), radius=radius, fill=bg, outline=border, width=1)

    if star:
        star_cx = 1 + pad_x + star_space * 0.36
        star_cy = (h + 2) / 2
        _draw_star_polygon(pdraw, star_cx, star_cy, max(3.5, th * 0.46), (248, 206, 104, 255))
        text_cx = 1 + pad_x + star_space + tw / 2
    else:
        text_cx = (w + 2) / 2

    pdraw.text((text_cx, (h + 2) / 2), text, fill=fg, font=font, anchor="mm")

    _safe_alpha_paste(canvas, patch, int(round(cx - (w + 2) / 2)), int(round(cy - (h + 2) / 2)))


def render_cached_png(
    seed: int,
    cfg: MapConfig,
    region: str = "triptych",
    size_px: int = 360,
    view: str = "diamond",
    show_labels: bool = True,
    lang: str = "sv",
) -> bytes:
    """Render and cache PNG on disk for instant gallery reloads."""
    cfg = cfg.normalized()
    lang = normalize_lang(lang)
    view = "square" if view == "square" else "diamond"
    size_px = max(200, min(1400, int(size_px)))

    key_str = (
        f"v5|{seed}|{cfg.maptype}|{cfg.mapsize}|{cfg.islandsize}|{cfg.difficulty}|"
        f"{cfg.gamemode}|{int(cfg.dlc12)}|{cfg.oldworldnpcs}|{cfg.oldworldpirate}|"
        f"{cfg.newworldnpcs}|{cfg.newworldpirate}|{region}|{size_px}|{view}|{int(show_labels)}|{lang}"
    )
    digest = hashlib.sha1(key_str.encode("utf-8")).hexdigest()[:20]
    cache_file = CACHE_DIR / f"{region}_{seed}_{digest}.png"

    if cache_file.exists():
        return cache_file.read_bytes()

    analysis = analyze_seed(seed, cfg, lang=lang)
    if region == "triptych":
        img = render_triptych_image(analysis, panel_size=size_px, view=view, show_labels=show_labels, lang=lang)
    else:
        rkey = region if region in ("old", "cape", "new") else "old"
        img = render_region_image(
            analysis["regions"][rkey],
            size_px=size_px,
            view=view,
            show_labels=show_labels,
            include_header=True,
            lang=lang,
        )

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    try:
        cache_file.write_bytes(png_bytes)
    except Exception:
        pass
    return png_bytes
