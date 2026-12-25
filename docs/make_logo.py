"""Generate docs/logo.png - the banner logo used at the top of README.md.

Uses the compass icon from packaging/icon.png and the fonts in docs/fonts/
(Cinzel and Cormorant Garamond, SIL Open Font License - see docs/fonts/OFL-*.txt).

Run:
    .venv\\Scripts\\python.exe docs\\make_logo.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "logo.png"
ICON = ROOT / "packaging" / "icon.png"
FONTS = ROOT / "docs" / "fonts"

W, H = 1280, 300
SS = 2  # supersampling factor for smooth edges

NAVY_TOP = (18, 40, 60)
NAVY_BOTTOM = (9, 23, 36)
BRASS = (212, 174, 102)
BRASS_BRIGHT = (231, 195, 125)
PARCHMENT = (244, 233, 210)
PARCHMENT_DIM = (217, 200, 168)
STEEL = (157, 184, 204)


def tracked_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: float) -> float:
    total = 0.0
    for i, ch in enumerate(text):
        total += draw.textlength(ch, font=font) + (tracking if i < len(text) - 1 else 0)
    return total


def draw_tracked(
    layer: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: float,
) -> float:
    x, y = xy
    for ch in text:
        layer.text((x, y), ch, font=font, fill=fill)
        x += layer.textlength(ch, font=font) + tracking
    return x - xy[0]


def gradient_text_mask(size: tuple[int, int], draw_fn) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw_fn(ImageDraw.Draw(mask))
    return mask


def main() -> None:
    w, h = W * SS, H * SS
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # ---------- Navy plaque with a vertical gradient ----------
    plaque = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(plaque)
    radius = 46 * SS
    for y in range(h):
        t = y / (h - 1)
        # subtle central light column plus vertical gradient
        col = tuple(int(NAVY_TOP[i] + (NAVY_BOTTOM[i] - NAVY_TOP[i]) * t) for i in range(3)) + (255,)
        pdraw.line([(0, y), (w, y)], fill=col)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    img.paste(plaque, (0, 0), mask)

    # soft warm glow behind the compass
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((40 * SS, 20 * SS, 300 * SS, 280 * SS), fill=(80, 120, 150, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(46 * SS))
    img = Image.alpha_composite(img, Image.composite(glow, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))

    # ---------- Compass icon ----------
    icon = Image.open(ICON).convert("RGBA")
    isz = 216 * SS
    icon = icon.resize((isz, isz), Image.LANCZOS)
    ix, iy = 42 * SS, (h - isz) // 2
    # soft shadow under icon
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((ix + 10 * SS, iy + 16 * SS, ix + isz - 10 * SS, iy + isz + 10 * SS), fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14 * SS))
    img = Image.alpha_composite(img, Image.composite(shadow, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))
    img.alpha_composite(icon, (ix, iy))

    # ---------- Text ----------
    cinzel_path = str(FONTS / "Cinzel.ttf")
    cormorant_path = str(FONTS / "CormorantGaramond-Italic.ttf")

    f_over = ImageFont.truetype(cinzel_path, 33 * SS)
    f_over.set_variation_by_name("Regular")
    f_title = ImageFont.truetype(cinzel_path, 76 * SS)
    f_title.set_variation_by_name("Bold")
    f_tag = ImageFont.truetype(cormorant_path, 34 * SS)
    f_tag.set_variation_by_name("Medium Italic")

    ld = ImageDraw.Draw(img)
    text_x = 288 * SS

    # Overline: ANNO 1800
    over_y = 54 * SS
    draw_tracked(ld, (text_x, over_y), "ANNO 1800", f_over, BRASS_BRIGHT + (255,), tracking=9 * SS)

    # Main title with a parchment gradient
    title_y = 96 * SS
    title_tracking = 2.5 * SS
    title_mask = Image.new("L", (w, h), 0)
    draw_tracked(ImageDraw.Draw(title_mask), (text_x, title_y), "MAP SEED EXPLORER", f_title, 255, title_tracking)
    title_w = tracked_width(ImageDraw.Draw(title_mask), "MAP SEED EXPLORER", f_title, title_tracking)

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    ty0, ty1 = title_y, title_y + 82 * SS
    for y in range(int(ty0), int(ty1) + 1):
        t = (y - ty0) / max(1, ty1 - ty0)
        c = tuple(int(PARCHMENT[i] + (PARCHMENT_DIM[i] - PARCHMENT[i]) * t) for i in range(3)) + (255,)
        gd.line([(0, y), (w, y)], fill=c)
    img.paste(grad, (0, 0), title_mask)

    # Divider: thin brass line with a small diamond
    div_y = 196 * SS
    line_start = text_x
    line_end = text_x + title_w
    ld = ImageDraw.Draw(img)
    ld.line([(line_start, div_y), (line_start + 190 * SS, div_y)], fill=BRASS + (190,), width=max(1, int(1.4 * SS)))
    diamond_cx = line_start + 204 * SS
    dr = 5 * SS
    ld.polygon(
        [(diamond_cx, div_y - dr), (diamond_cx + dr, div_y), (diamond_cx, div_y + dr), (diamond_cx - dr, div_y)],
        fill=BRASS_BRIGHT + (255,),
    )
    ld.line(
        [(diamond_cx + 14 * SS, div_y), (line_end, div_y)],
        fill=BRASS + (190,),
        width=max(1, int(1.4 * SS)),
    )

    # Tagline
    tag_y = 210 * SS
    draw_tracked(ld, (text_x + 2 * SS, tag_y), "Victorian chart gallery & riverless seed database", f_tag, STEEL + (255,), tracking=0.6 * SS)

    # ---------- Brass frame ----------
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle((3 * SS, 3 * SS, w - 3 * SS - 1, h - 3 * SS - 1), radius=radius, outline=BRASS + (235,), width=3 * SS)
    od.rounded_rectangle((13 * SS, 13 * SS, w - 13 * SS - 1, h - 13 * SS - 1), radius=radius - 10 * SS, outline=BRASS + (70,), width=1 * SS)
    img = Image.alpha_composite(img, overlay)

    # ---------- Downsample and save ----------
    out = img.resize((W, H), Image.LANCZOS)
    out.save(OUT, optimize=True)
    print("Wrote", OUT, f"({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
