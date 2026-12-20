#!/usr/bin/env python3
"""Generate static GitHub stats SVGs for the profile README.

Uses only the GitHub REST API and the Python standard library.
Outputs:
  assets/stats.svg
  assets/top-langs.svg
"""

import html
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

USER = os.environ.get("STATS_USER", "whitsats")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"

BG = "#0D1117"
BORDER = "#30363D"
TITLE = "#00E5FF"
ACCENT = "#BD93F9"
TEXT = "#C9D1D9"
MUTED = "#8B949E"
FONT = "'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif"


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    req.add_header("User-Agent", "whitsats-profile-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def get_optional(url, default):
    try:
        return get(url)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
        return default


def fetch_stats():
    user = get(f"{API}/users/{USER}")
    repos = []
    page = 1
    while True:
        batch = get(f"{API}/users/{USER}/repos?per_page=100&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    own_repos = [r for r in repos if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in own_repos)

    lang_bytes = defaultdict(int)
    for repo in own_repos:
        if not repo.get("language"):
            continue
        langs = get_optional(f"{API}/repos/{USER}/{repo['name']}/languages", {})
        for lang, count in langs.items():
            lang_bytes[lang] += count

    total = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_langs = [(lang, count * 100.0 / total) for lang, count in top_langs]

    return {
        "repos": user.get("public_repos", len(repos)),
        "stars": stars,
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "top_langs": top_langs,
    }


def esc(text):
    return html.escape(str(text), quote=True)


def card_open(title, subtitle=""):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="190" viewBox="0 0 420 190" role="img" aria-label="' + esc(title) + '">',
        f'<rect x="0.5" y="0.5" width="419" height="189" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="24" y="34" fill="{TITLE}" font-family="{FONT}" font-size="16" font-weight="700">{esc(title)}</text>',
    ]
    if subtitle:
        parts.append(
            f'<text x="396" y="34" fill="{MUTED}" font-family="{FONT}" font-size="11" text-anchor="end">{esc(subtitle)}</text>'
        )
    parts.append(f'<line x1="24" y1="46" x2="396" y2="46" stroke="{BORDER}" stroke-width="1"/>')
    return parts


def build_stats_svg(data):
    items = [
        ("公开仓库", f"{data['repos']:,}"),
        ("累计 Star", f"{data['stars']:,}"),
        ("关注者", f"{data['followers']:,}"),
        ("关注", f"{data['following']:,}"),
    ]
    parts = card_open("GitHub 统计", f"@{USER}")
    coords = [(24, 84), (222, 84), (24, 156), (222, 156)]
    for (label, value), (x, y) in zip(items, coords):
        parts.append(
            f'<text x="{x}" y="{y - 24}" fill="{MUTED}" font-family="{FONT}" font-size="12">{esc(label)}</text>'
        )
        parts.append(
            f'<text x="{x}" y="{y}" fill="{TEXT}" font-family="{FONT}" font-size="24" font-weight="700">{esc(value)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def build_langs_svg(data):
    langs = data["top_langs"] or [("N/A", 100.0)]
    parts = card_open("常用语言", f"@{USER}")
    bar_x, bar_w, bar_h = 24, 372, 6
    y = 72
    for i, (lang, pct) in enumerate(langs):
        color = TITLE if i % 2 == 0 else ACCENT
        fill_w = max(2.0, bar_w * pct / 100.0)
        parts.append(
            f'<text x="{bar_x}" y="{y}" fill="{TEXT}" font-family="{FONT}" font-size="12">{esc(lang)}</text>'
        )
        parts.append(
            f'<text x="{bar_x + bar_w}" y="{y}" fill="{MUTED}" font-family="{FONT}" font-size="12" text-anchor="end">{pct:.1f}%</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y + 6}" width="{bar_w}" height="{bar_h}" rx="3" fill="#161B22"/>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y + 6}" width="{fill_w:.1f}" height="{bar_h}" rx="3" fill="{color}"/>'
        )
        y += 24
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    data = fetch_stats()
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "stats.svg").write_text(build_stats_svg(data), encoding="utf-8")
    (ASSETS / "top-langs.svg").write_text(build_langs_svg(data), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
