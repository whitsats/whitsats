#!/usr/bin/env python3
"""Generate terminal/pixel themed SVG assets for the whitsats profile README.

Outputs (assets/):
  hero_dark.svg, hero_light.svg
  btn_blog_dark.svg, btn_blog_light.svg
  btn_github_dark.svg, btn_github_light.svg
  btn_email_dark.svg, btn_email_light.svg
"""

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"

MONO = "Consolas, Menlo, 'DejaVu Sans Mono', 'Microsoft YaHei', 'PingFang SC', monospace"
SANS = "'Segoe UI', 'PingFang SC', 'Microsoft YaHei', Ubuntu, sans-serif"

THEMES = {
    "dark": {
        "page": "#161B22",
        "panel": "#0D1117",
        "bar": "#1C2128",
        "border": "#30363D",
        "text": "#C9D1D9",
        "muted": "#8B949E",
        "dim": "#484F58",
        "orange": "#F76E0A",
        "green": "#3FB950",
        "blue": "#A5D6FF",
        "dino": "#56B870",
        "belly": "#8BD69A",
        "spot": "#E3B341",
        "eye": "#F0F6FC",
        "pupil": "#0D1117",
        "outline": "#0D1117",
        "btn_bg": "#161B22",
        "btn_border": "#363C43",
    },
    "light": {
        "page": "#F6F8FA",
        "panel": "#FFFFFF",
        "bar": "#EAEEF2",
        "border": "#D0D7DE",
        "text": "#1F2328",
        "muted": "#656D76",
        "dim": "#AFB8C1",
        "orange": "#D9480F",
        "green": "#1A7F37",
        "blue": "#0969DA",
        "dino": "#4FA65A",
        "belly": "#A7D9AE",
        "spot": "#D4A72C",
        "eye": "#FFFFFF",
        "pupil": "#1F2328",
        "outline": "#1F2328",
        "btn_bg": "#FFFFFF",
        "btn_border": "#D0D7DE",
    },
}


def build_dino_grid():
    """Pixel dinosaur facing left, inspired by the avatar: green body, spots, heart."""
    W, H = 44, 32
    g = [["."] * W for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = c

    def ellipse(cx, cy, rx, ry, c, cond=lambda x, y: True):
        for y in range(H):
            for x in range(W):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and cond(x, y):
                    put(x, y, c)

    def poly(pts, c):
        n = len(pts)
        for y in range(H):
            for x in range(W):
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                        inside = not inside
                    j = i
                if inside:
                    put(x, y, c)

    poly([(26, 13), (37, 7), (43, 6), (43, 10), (39, 12), (35, 16), (31, 20)], "g")
    ellipse(25, 17, 10, 7, "g")
    ellipse(24, 19, 7, 4, "b", lambda x, y: y >= 17)
    ellipse(13, 10, 8, 7.5, "g")
    ellipse(18, 13, 5, 5, "g")
    for (x0, y0, x1, y1) in [(17, 21, 22, 29), (27, 20, 32, 29)]:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, "g")
    for y in range(28, 30):
        for x in range(14, 23):
            put(x, y, "g")
        for x in range(24, 33):
            put(x, y, "g")
    for (x, y) in [(14, 15), (15, 15), (16, 15), (15, 16), (16, 16)]:
        put(x, y, "g")
    for (x, y) in [(26, 14), (27, 14), (30, 16), (31, 16), (22, 12), (29, 18), (24, 11)]:
        put(x, y, "y")
    for y in range(7, 10):
        for x in range(9, 12):
            put(x, y, "w")
    put(9, 8, "p")
    put(10, 8, "p")
    for x in range(6, 11):
        put(x, 12, "k")

    snap = [row[:] for row in g]
    for y in range(H):
        for x in range(W):
            if g[y][x] in "gbywp":
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and g[ny][nx] == ".":
                        snap[ny][nx] = "k"
    g = snap

    heart = ["hh.hh", "hhhhh", "hhhhh", ".hhh.", ".h.h."]
    for dy, row in enumerate(heart):
        for dx, ch in enumerate(row):
            if ch == "h":
                put(2 + dx, 2 + dy, "h")
    return g


DINO = build_dino_grid()


def rows_to_rects(grid, ox, oy, cell, colors):
    """Merge consecutive same-color cells per row into rects."""
    out = []
    for y, row in enumerate(grid):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == "." or ch not in colors:
                x += 1
                continue
            x2 = x + 1
            while x2 < len(row) and row[x2] == ch:
                x2 += 1
            out.append(
                f'<rect x="{ox + x * cell}" y="{oy + y * cell}" width="{(x2 - x) * cell}" height="{cell}" fill="{colors[ch]}"/>'
            )
            x = x2
    return out


def terminal_lines(x, y, step, lines, size=15):
    """lines: list of list of (text, color) tuples."""
    out = []
    for i, parts in enumerate(lines):
        spans = "".join(
            f'<tspan fill="{color}">{html.escape(text)}</tspan>' for text, color in parts
        )
        out.append(f'<text x="{x}" y="{y + i * step}" font-size="{size}">{spans}</text>')
    return out


def build_hero(theme):
    t = THEMES[theme]
    W, H = 1000, 500
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="whitsats — 航玮 · 独立开发者 · AI 全栈 · 游戏与汉化">',
        f'<rect x="0" y="0" width="{W}" height="{H}" rx="16" fill="{t["page"]}"/>',
        f'<rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>',
        f'<path d="M28 16h944a12 12 0 0 1 12 12v18H16V28a12 12 0 0 1 12-12z" fill="{t["bar"]}"/>',
        f'<line x1="16" y1="46" x2="{W - 16}" y2="46" stroke="{t["border"]}" stroke-width="1"/>',
        f'<rect x="38" y="27" width="12" height="12" fill="{t["orange"]}"/>',
        f'<rect x="58" y="27" width="12" height="12" fill="{t["green"]}"/>',
        f'<rect x="78" y="27" width="12" height="12" fill="{t["dim"]}"/>',
        f'<text x="106" y="38" fill="{t["muted"]}" font-size="14">whitsats@github: ~</text>',
        f'<text x="952" y="38" fill="{t["muted"]}" font-size="13" text-anchor="end">zsh · 96×24</text>',
    ]

    # Left pane: pixel dino
    ox, oy, cell = 58, 102, 9
    dino_colors = {
        "k": t["outline"],
        "g": t["dino"],
        "b": t["belly"],
        "y": t["spot"],
        "w": t["eye"],
        "p": t["pupil"],
        "h": t["orange"],
    }
    parts.append(
        f'<line x1="58" y1="{oy + 30 * cell + 2}" x2="452" y2="{oy + 30 * cell + 2}" stroke="{t["dim"]}" stroke-width="1" stroke-dasharray="4 6"/>'
    )
    heart_grid = [["." for _ in range(44)] for _ in range(32)]
    for dy, row in enumerate(["hh.hh", "hhhhh", "hhhhh", ".hhh.", ".h.h."]):
        for dx, ch in enumerate(row):
            if ch == "h":
                heart_grid[2 + dy][2 + dx] = ch
    parts.append("<g>")
    parts.append(
        '<animateTransform attributeName="transform" type="translate" values="0,0;0,-4;0,0" keyTimes="0;0.5;1" dur="2.4s" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>'
    )
    parts.extend(rows_to_rects(heart_grid, ox, oy, cell, {"h": t["orange"]}))
    parts.append("</g>")
    body_grid = [["." if ch == "h" else ch for ch in row] for row in DINO]
    parts.extend(rows_to_rects(body_grid, ox, oy, cell, dino_colors))
    ex, ey = ox + 9 * cell, oy + 7 * cell
    parts.append(
        f'<rect x="{ex}" y="{ey}" width="{3 * cell}" height="{3 * cell}" fill="{t["dino"]}">'
        '<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;0.90;0.93;0.97;1" dur="4.2s" calcMode="discrete" repeatCount="indefinite"/>'
        "</rect>"
    )
    for (sx, sy, c) in [(412, 118, t["orange"]), (430, 146, t["muted"]), (70, 86, t["muted"])]:
        parts.append(f'<path d="M{sx} {sy - 5}h2v4h4v2h-4v4h-2v-4h-4v-2h4z" fill="{c}"/>')
    cap_y = 446
    parts.append(
        f'<text x="58" y="{cap_y}" font-size="14"><tspan fill="{t["orange"]}">~/whitsats $</tspan><tspan fill="{t["text"]}"> ./dino</tspan></text>'
    )
    parts.append(
        f'<rect x="230" y="{cap_y - 12}" width="9" height="14" fill="{t["orange"]}">'
        '<animate attributeName="opacity" values="1;0" dur="1.06s" calcMode="discrete" repeatCount="indefinite"/>'
        "</rect>"
    )
    parts.append(
        f'<line x1="472" y1="74" x2="472" y2="462" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="2 6"/>'
    )

    # Right pane
    x = 498
    parts.append(f'<text x="{x}" y="116" fill="{t["orange"]}" font-size="66" font-weight="700" letter-spacing="-1">whitsats</text>')
    parts.append(
        f'<text x="{x}" y="154" fill="{t["text"]}" font-size="18" font-family="{SANS}">航玮 · 独立开发者 · AI 全栈 · 游戏与汉化</text>'
    )
    parts.append(
        f'<line x1="{x}" y1="178" x2="952" y2="178" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="2 6"/>'
    )
    O, G, B, T, M = t["orange"], t["green"], t["blue"], t["text"], t["muted"]
    lines = [
        [("$ ", O), ("whoami", T)],
        [("航玮 — 独立开发者，写代码、做汉化、造小游戏", T)],
        [("$ ", O), ("ls ~/projects", T)],
        [("neon-rift/", G), ("   ", T), ("ai-dev-textbook/", G), ("   ", T), ("chobits-ps2-zh/", G)],
        [("langgraph-agent-course/", G), ("   ", T), ("sdd-course/", G)],
        [("$ ", O), ("cat contact.txt", T)],
        [("web   ", M), ("whitsats.github.io", B)],
        [("mail  ", M), ("whitsats@hotmail.com", B)],
    ]
    parts.extend(terminal_lines(x, 214, 27, lines, size=15))
    py = 456
    parts.append(
        f'<text x="{x}" y="{py}" font-size="15"><tspan fill="{G}">whitsats@github</tspan><tspan fill="{M}">:</tspan><tspan fill="{B}">~</tspan><tspan fill="{O}">$ </tspan></text>'
    )
    parts.append(
        f'<rect x="{x + 166}" y="{py - 13}" width="9" height="16" fill="{t["orange"]}">'
        '<animate attributeName="opacity" values="1;0" dur="1.06s" calcMode="discrete" repeatCount="indefinite"/>'
        "</rect>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


ICON_TERMINAL = [
    "............",
    ".##########.",
    ".#........#.",
    ".#.##.....#.",
    ".#...#....#.",
    ".#..#.....#.",
    ".#.##.....#.",
    ".#........#.",
    ".#........#.",
    ".##########.",
    "............",
    "............",
]

ICON_BRANCH = [
    "............",
    "..##........",
    "..##....##..",
    "..##....##..",
    "..##....##..",
    "..##....##..",
    "..######....",
    "..##........",
    "..##........",
    "..##........",
    "..##........",
    "............",
]

ICON_MAIL = [
    "............",
    "............",
    "############",
    "#..........#",
    "##........##",
    "#.##....##.#",
    "#...####...#",
    "#..........#",
    "#..........#",
    "############",
    "............",
    "............",
]


def bitmap_to_path(grid, cell):
    d = []
    for y, row in enumerate(grid):
        x = 0
        while x < len(row):
            if row[x] != "#":
                x += 1
                continue
            x2 = x + 1
            while x2 < len(row) and row[x2] == "#":
                x2 += 1
            d.append(f"M{x * cell} {y * cell}h{(x2 - x) * cell}v{cell}h-{(x2 - x) * cell}z")
            x = x2
    return "".join(d)


def build_button(theme, label, accent_key, icon_name):
    t = THEMES[theme]
    accent = t[accent_key]
    W, H = 284, 60
    px = 2
    icon = {"terminal": ICON_TERMINAL, "branch": ICON_BRANCH, "mail": ICON_MAIL}[icon_name]
    label_w = len(label) * 11
    icon_w = 12 * px
    gap = 12
    content_w = icon_w + gap + label_w
    start_x = (W - content_w) / 2
    icon_x = start_x
    icon_y = (H - 3 - icon_w) / 2 - 1
    text_x = start_x + icon_w + gap
    text_y = 35.5

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="{html.escape(label)}">',
        '<style>.px{shape-rendering:crispEdges;}</style>',
        '<g class="px">',
        f'<path d="M6 0h{W - 12}v3h3v{H - 9}h-3v3H6v-3H3V3h3z" fill="{t["btn_border"]}"/>',
        f'<path d="M9 3h{W - 18}v3h3v{H - 15}h-3v3H9v-3H6V6h3z" fill="{t["btn_bg"]}"/>',
        f'<rect x="9" y="{H - 6}" width="{W - 18}" height="3" fill="{accent}"/>',
        "</g>",
    ]
    parts.append(f'<g transform="translate({icon_x:.2f},{icon_y:.2f})" fill="{accent}">')
    if icon_name in ("mail", "branch"):
        dur = "2.4s" if icon_name == "mail" else "2.8s"
        parts.append(
            f'<animateTransform attributeName="transform" type="translate" additive="sum" values="0,0;0,-3;0,0" keyTimes="0;0.85;0.95" dur="{dur}" calcMode="discrete" repeatCount="indefinite"/>'
        )
    parts.append(f'<path d="{bitmap_to_path(icon, px)}"/>')
    if icon_name == "terminal":
        parts.append(
            f'<rect x="{6 * px}" y="{7 * px}" width="{2 * px}" height="{1 * px}" fill="{accent}">'
            '<animate attributeName="opacity" values="1;0" dur="1.06s" calcMode="discrete" repeatCount="indefinite"/>'
            "</rect>"
        )
    if icon_name == "branch":
        parts.append(
            f'<rect x="{7 * px}" y="{2 * px}" width="{2 * px}" height="{2 * px}" fill="{t["btn_bg"]}">'
            '<animate attributeName="opacity" values="0;1;0" keyTimes="0;0.5;1" dur="2.8s" calcMode="discrete" repeatCount="indefinite"/>'
            "</rect>"
        )
    parts.append("</g>")
    parts.append(
        f'<text x="{text_x:.2f}" y="{text_y}" font-size="18" fill="{t["text"]}">{html.escape(label)}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (ASSETS / f"hero_{theme}.svg").write_text(build_hero(theme), encoding="utf-8")
        (ASSETS / f"btn_blog_{theme}.svg").write_text(
            build_button(theme, "Blog", "orange", "terminal"), encoding="utf-8"
        )
        (ASSETS / f"btn_github_{theme}.svg").write_text(
            build_button(theme, "GitHub", "green", "branch"), encoding="utf-8"
        )
        (ASSETS / f"btn_email_{theme}.svg").write_text(
            build_button(theme, "Email", "blue", "mail"), encoding="utf-8"
        )
    print("generated hero and button SVGs")


if __name__ == "__main__":
    main()
