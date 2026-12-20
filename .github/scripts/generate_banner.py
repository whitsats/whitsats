#!/usr/bin/env python3
"""Generate the profile banner SVG (assets/banner.svg)."""

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "banner.svg"

BG = "#0D1117"
BORDER = "#21262D"
TEXT = "#C9D1D9"
MUTED = "#8B949E"
ACCENT = "#58A6FF"
FONT = "'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif"

NAME = "whitsats"
SUBTITLE = "航玮 · 独立开发者 · AI 全栈 · 游戏与汉化"


def build_banner():
    return "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-label="whitsats">',
            f'<rect x="0.5" y="0.5" width="1199" height="299" rx="14" fill="{BG}" stroke="{BORDER}"/>',
            f'<rect x="80" y="86" width="56" height="4" rx="2" fill="{ACCENT}"/>',
            f'<text x="80" y="176" fill="{TEXT}" font-family="{FONT}" font-size="92" font-weight="500" letter-spacing="-1">{html.escape(NAME)}</text>',
            f'<text x="82" y="226" fill="{MUTED}" font-family="{FONT}" font-size="26" font-weight="400">{html.escape(SUBTITLE)}</text>',
            "</svg>",
        ]
    ) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_banner(), encoding="utf-8")
    print(f"wrote {OUT}")
