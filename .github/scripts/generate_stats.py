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
BORDER = "#21262D"
ACCENT = "#58A6FF"
TEXT = "#C9D1D9"
MUTED = "#8B949E"
TRACK = "#161B22"
BAR_MUTED = "#6E7681"
FONT = "'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif"

CARD_W = 400
CARD_H = 170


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


def card_open(title):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W}" height="{CARD_H}" viewBox="0 0 {CARD_W} {CARD_H}" role="img" aria-label="{esc(title)}">',
        f'<rect x="0.5" y="0.5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="24" y="32" fill="{MUTED}" font-family="{FONT}" font-size="12" font-weight="600" letter-spacing="0.5">{esc(title)}</text>',
        f'<line x1="24" y1="44" x2="{CARD_W - 24}" y2="44" stroke="{BORDER}" stroke-width="1"/>',
    ]


def build_stats_svg(data):
    items = [
        ("公开仓库", f"{data['repos']:,}"),
        ("累计 Star", f"{data['stars']:,}"),
        ("关注者", f"{data['followers']:,}"),
        ("关注", f"{data['following']:,}"),
    ]
    parts = card_open("GITHUB STATS")
    for i, (label, value) in enumerate(items):
        x = 24 + i * 94
        parts.append(
            f'<text x="{x}" y="{CARD_H - 58}" fill="{MUTED}" font-family="{FONT}" font-size="11">{esc(label)}</text>'
        )
        parts.append(
            f'<text x="{x}" y="{CARD_H - 28}" fill="{TEXT}" font-family="{FONT}" font-size="22" font-weight="600">{esc(value)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def build_langs_svg(data):
    langs = data["top_langs"] or [("N/A", 100.0)]
    parts = card_open("LANGUAGES")
    bar_x, bar_w, bar_h = 24, CARD_W - 48, 4
    y = 66
    for i, (lang, pct) in enumerate(langs):
        color = ACCENT if i == 0 else BAR_MUTED
        fill_w = max(2.0, bar_w * pct / 100.0)
        parts.append(
            f'<text x="{bar_x}" y="{y}" fill="{TEXT}" font-family="{FONT}" font-size="11">{esc(lang)}</text>'
        )
        parts.append(
            f'<text x="{bar_x + bar_w}" y="{y}" fill="{MUTED}" font-family="{FONT}" font-size="11" text-anchor="end">{pct:.1f}%</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y + 5}" width="{bar_w}" height="{bar_h}" rx="2" fill="{TRACK}"/>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y + 5}" width="{fill_w:.1f}" height="{bar_h}" rx="2" fill="{color}"/>'
        )
        y += 20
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
