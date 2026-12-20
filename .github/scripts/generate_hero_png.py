#!/usr/bin/env python3
"""Generate the 1392x752 profile hero PNGs (dark + light) from assets/avatar.png.

Layout follows the approved draft: a dark terminal window with the avatar on the
left, a dashed divider, and the name + terminal info on the right.

Usage:
  python3 .github/scripts/generate_hero_png.py
"""

import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
AVATAR = ASSETS / "avatar.png"
FONT_CACHE = Path(os.environ.get("WHITSATS_FONT_CACHE", "/tmp/whitsats-fonts"))

W, H = 1392, 752

FONTS = {
    "mono_bold": (
        "JetBrainsMono-Bold.ttf",
        "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Bold.ttf",
    ),
    "mono": (
        "JetBrainsMono-Regular.ttf",
        "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Regular.ttf",
    ),
    "cjk": (
        "NotoSansCJKsc-Regular.otf",
        "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf",
    ),
}

THEMES = {
    "dark": {
        "outer": "#1E1E1E",
        "window": "#262626",
        "border": "#4A4A4A",
        "titlebar_line": "#3A3A3A",
        "dot1": "#F97316",
        "dot2": "#EAB308",
        "dot3": "#6B7F6B",
        "scan": (255, 255, 255, 8),
        "dash": "#6B4A2F",
        "orange": "#F97316",
        "text": "#E6E6E6",
        "muted": "#9A9A9A",
        "blue": "#7AA2F7",
        "green": "#7EE787",
        "star": "#F97316",
        "star_dim": "#8A6A4F",
        "avatar_border": "#F97316",
    },
    "light": {
        "outer": "#E6E8EB",
        "window": "#F7F8FA",
        "border": "#C9CED6",
        "titlebar_line": "#D8DDE3",
        "dot1": "#E8590C",
        "dot2": "#D4A72C",
        "dot3": "#7D8F7D",
        "scan": (31, 35, 40, 7),
        "dash": "#D9A27A",
        "orange": "#D9480F",
        "text": "#1F2328",
        "muted": "#656D76",
        "blue": "#0969DA",
        "green": "#1A7F37",
        "star": "#D9480F",
        "star_dim": "#D9A27A",
        "avatar_border": "#D9480F",
    },
}


def ensure_fonts():
    FONT_CACHE.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, (name, url) in FONTS.items():
        p = FONT_CACHE / name
        if not p.exists() or p.stat().st_size < 1000:
            print(f"downloading {name} ...")
            urllib.request.urlretrieve(url, p)
        paths[key] = str(p)
    return paths


def font(path, size):
    return ImageFont.truetype(path, size)


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def draw_star(draw, cx, cy, r, color):
    """Small pixel-style plus sparkle."""
    s = max(1, r // 3)
    draw.rectangle((cx - r, cy - s, cx + r, cy + s), fill=color)
    draw.rectangle((cx - s, cy - r, cx + s, cy + r), fill=color)


def build(theme_name, fonts):
    t = THEMES[theme_name]
    img = Image.new("RGB", (W, H), t["outer"])
    draw = ImageDraw.Draw(img)

    # Window
    wx, wy, ww, wh = 42, 30, 1308, 692
    radius = 28
    draw.rounded_rectangle((wx, wy, wx + ww, wy + wh), radius=radius, fill=t["window"], outline=t["border"], width=2)

    # Title bar line
    bar_y = 110
    draw.line((wx + 2, bar_y, wx + ww - 2, bar_y), fill=t["titlebar_line"], width=2)

    # Window dots
    for cx, key in ((80, "dot1"), (112, "dot2"), (144, "dot3")):
        draw.ellipse((cx - 10, 60 - 10, cx + 10, 60 + 10), fill=t[key])

    # Scanlines clipped to the window
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(wy + 2, wy + wh - 2, 4):
        od.line((wx + 2, y, wx + ww - 2, y), fill=t["scan"], width=1)
    win_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(win_mask).rounded_rectangle((wx, wy, wx + ww, wy + wh), radius=radius, fill=255)
    overlay.putalpha(Image.composite(overlay.getchannel("A"), Image.new("L", (W, H), 0), win_mask))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Vertical dashed divider
    dx = 537
    y = bar_y + 8
    while y < wy + wh - 12:
        draw.line((dx, y, dx, min(y + 9, wy + wh - 12)), fill=t["dash"], width=2)
        y += 18

    # Pixel stars
    stars = [
        (1150, 104, 5, "star"), (1180, 180, 4, "star_dim"), (1040, 236, 4, "star"),
        (1200, 326, 5, "star"), (1040, 430, 4, "star_dim"), (1285, 550, 5, "star"),
        (1180, 640, 4, "star"), (330, 666, 5, "star"), (1262, 190, 2, "star_dim"),
        (1100, 560, 2, "star_dim"), (620, 660, 2, "star_dim"),
    ]
    for sx, sy, r, key in stars:
        draw_star(draw, sx, sy, r, t[key])

    # Avatar: square, proportional, rounded, 4px orange border, vertically centered
    avatar_size = 470
    ax = (wx + dx) // 2 - avatar_size // 2
    ay = bar_y + (wy + wh - bar_y) // 2 - avatar_size // 2
    src = Image.open(AVATAR).convert("RGB")
    sw, sh = src.size
    side = min(sw, sh)
    left = (sw - side) // 2
    top = (sh - side) // 2
    src = src.crop((left, top, left + side, top + side))
    src = src.resize((avatar_size, avatar_size), Image.LANCZOS)

    border = 4
    draw.rounded_rectangle(
        (ax - border, ay - border, ax + avatar_size + border - 1, ay + avatar_size + border - 1),
        radius=22,
        fill=t["avatar_border"],
    )
    img.paste(src, (ax, ay), rounded_mask((avatar_size, avatar_size), 18))
    draw = ImageDraw.Draw(img)

    # Small orange cursor block under the avatar
    cx = (wx + dx) // 2
    draw.rectangle((cx - 5, 672, cx + 5, 694), fill=t["orange"])

    # Right column
    x = 594
    f_name = font(fonts["mono_bold"], 104)
    draw.text((x, 340), "whitsats", font=f_name, fill=t["orange"], anchor="ls")

    f_sub = font(fonts["cjk"], 36)
    draw.text((x, 398), "独立开发者 · AI 全栈 · 游戏与汉化", font=f_sub, fill=t["text"], anchor="ls")

    f_term = font(fonts["mono"], 28)
    lines = [
        (498, [("$ ", t["orange"]), ("web", t["blue"]), ("   ", t["text"]), ("whitsats.github.io", t["blue"])]),
        (542, [("$ ", t["orange"]), ("mail", t["blue"]), ("  ", t["text"]), ("whitsats@hotmail.com", t["blue"])]),
        (586, [("$ ", t["orange"]), ("ls", t["green"]), ("    ", t["text"]), ("neon-rift  chobits  models", t["green"])]),
    ]
    for baseline, spans in lines:
        cx = x
        for text, color in spans:
            draw.text((cx, baseline), text, font=f_term, fill=color, anchor="ls")
            cx += draw.textlength(text, font=f_term)

    out = ASSETS / f"hero_{theme_name}.png"
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} ({out.stat().st_size} bytes)")


def main():
    if not AVATAR.exists():
        sys.exit(f"missing avatar: {AVATAR}")
    fonts = ensure_fonts()
    ASSETS.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        build(theme, fonts)


if __name__ == "__main__":
    main()
