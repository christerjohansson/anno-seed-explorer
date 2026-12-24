"""Generate packaging/icon.ico + packaging/icon.png (compass rose matching the app favicon).

Run:  .venv\\Scripts\\python.exe packaging\\make_icon.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
S = 1024  # draw at high resolution, then downsample


def _poly(points, color, outline=None, width=0):
    draw.polygon(points, fill=color)
    if outline:
        draw.line(points + [points[0]], fill=outline, width=width, joint="curve")


# ---------- Background: navy disc with subtle radial gradient ----------
bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = bg.load()
cx = cy = S / 2
r_outer = 492
for y in range(S):
    for x in range(S):
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        if d <= r_outer:
            t = d / r_outer
            # centre #1d3a52 -> edge #0b1a29
            r = int(29 + (11 - 29) * t)
            g = int(58 + (26 - 58) * t)
            b = int(82 + (41 - 82) * t)
            # soft top-left light
            glow = max(0.0, 1.0 - math.hypot(dx + 180, dy + 200) / 520)
            r = min(255, int(r + 26 * glow))
            g = min(255, int(g + 34 * glow))
            b = min(255, int(b + 40 * glow))
            px[x, y] = (r, g, b, 255)

draw = ImageDraw.Draw(bg, "RGBA")

# ---------- Brass rings ----------
draw.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), outline=(212, 174, 102, 255), width=56)
draw.ellipse((cx - 414, cy - 414, cx + 414, cy + 414), outline=(212, 174, 102, 120), width=10)

# tick marks on the inner ring (every 15 degrees)
for deg in range(0, 360, 15):
    a = math.radians(deg)
    major = deg % 45 == 0
    r1 = 372
    r2 = 408 if major else 392
    draw.line(
        (cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
        fill=(212, 174, 102, 190 if major else 110),
        width=12 if major else 6,
    )

# ---------- Secondary diagonal points ----------
for deg in (45, 135, 225, 315):
    a = math.radians(deg)
    tip = (cx + 322 * math.cos(a), cy + 322 * math.sin(a))
    a1 = a + math.radians(90)
    left = (cx + 54 * math.cos(a1), cy + 54 * math.sin(a1))
    right = (cx - 54 * math.cos(a1), cy - 54 * math.sin(a1))
    _poly([tip, left, (cx, cy), right], (146, 111, 59, 235), outline=(88, 64, 32, 255), width=5)

# ---------- Main compass star ----------
GOLD = (242, 210, 142, 255)
GOLD_DARK = (196, 154, 84, 255)
SILVER = (201, 219, 232, 255)
SILVER_DARK = (141, 168, 189, 255)
OUT = (30, 22, 10, 230)

# bottom (S)
_poly([(512, 892), (592, 592), (512, 512), (432, 592)], SILVER, outline=(70, 90, 105, 255), width=5)
_poly([(512, 892), (592, 592), (512, 512)], SILVER_DARK)
# left (W)
_poly([(132, 512), (432, 432), (512, 512), (432, 592)], SILVER, outline=(70, 90, 105, 255), width=5)
_poly([(132, 512), (432, 432), (512, 512)], SILVER_DARK)
# top (N)
_poly([(512, 132), (592, 432), (512, 512), (432, 432)], GOLD, outline=(95, 68, 25, 255), width=5)
_poly([(512, 132), (512, 512), (432, 432)], GOLD_DARK)
# right (E)
_poly([(892, 512), (592, 432), (512, 512), (592, 592)], GOLD, outline=(95, 68, 25, 255), width=5)
_poly([(892, 512), (592, 432), (512, 512)], GOLD_DARK)

# centre boss
draw.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(18, 34, 48, 255), outline=(212, 174, 102, 255), width=12)
draw.ellipse((cx - 40, cy - 40, cx + 40, cy + 40), fill=(250, 243, 224, 255))

# ---------- Save PNG + multi-size ICO ----------
png = bg.resize((512, 512), Image.LANCZOS)
png.save(HERE / "icon.png")

ico_sizes = [(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (96, 96), (128, 128), (256, 256)]
bg.save(HERE / "icon.ico", format="ICO", sizes=ico_sizes)
print("Wrote", HERE / "icon.png", "and", HERE / "icon.ico")
