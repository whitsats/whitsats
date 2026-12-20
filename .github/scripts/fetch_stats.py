#!/usr/bin/env python3
"""Fetch public GitHub statistics for the whitsats profile card with incremental LOC caching.

Zero external dependencies (Python 3 standard library only).
Uses GITHUB_TOKEN (built-in Actions token works for all public repositories;
optional STATS_TOKEN secret can be provided if desired).
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "cache"
LOC_CACHE_FILE = CACHE_DIR / "loc.json"
STATS_FILE = CACHE_DIR / "stats.json"

LOGIN = os.environ.get("GH_LOGIN", "whitsats")
TOKEN = (os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
GRAPHQL_URL = "https://api.github.com/graphql"


def gql(query: str, variables: dict | None = None) -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required to query GitHub GraphQL API")
    payload = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "whitsats-profile-stats",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {body}") from exc
    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors'][:2]}")
    return data["data"]


REPOS_QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    createdAt
    repositories(
      first: 100
      after: $after
      ownerAffiliations: OWNER
      privacy: PUBLIC
      orderBy: { field: PUSHED_AT, direction: DESC }
    ) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        isFork
        isEmpty
        stargazerCount
        primaryLanguage { name }
        languages(first: 8, orderBy: { field: SIZE, direction: DESC }) {
          edges { size node { name } }
        }
        defaultBranchRef {
          name
          target {
            ... on Commit {
              oid
              history { totalCount }
            }
          }
        }
      }
    }
  }
}
"""

HISTORY_QUERY = """
query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 100, after: $after) {
            pageInfo { hasNextPage endCursor }
            nodes {
              oid
              additions
              deletions
              author {
                user { login }
              }
            }
          }
        }
      }
    }
  }
}
"""


def walk_repo_loc(owner: str, name: str, max_pages: int = 12) -> tuple[int, int, int]:
    """Walk commit history of default branch to sum additions, deletions, and commits."""
    additions = 0
    deletions = 0
    commits = 0
    cursor = None
    for _ in range(max_pages):
        data = gql(HISTORY_QUERY, {"owner": owner, "name": name, "after": cursor})
        ref = (data.get("repository") or {}).get("defaultBranchRef")
        if not ref or not ref.get("target"):
            break
        hist = ref["target"]["history"]
        for node in hist.get("nodes") or []:
            if not node:
                continue
            commits += 1
            additions += int(node.get("additions") or 0)
            deletions += int(node.get("deletions") or 0)
        page = hist.get("pageInfo") or {}
        if not page.get("hasNextPage"):
            break
        cursor = page.get("endCursor")
    return commits, additions, deletions


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def main() -> int:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    loc_cache: dict = load_json(LOC_CACHE_FILE, {})

    repos = []
    created_at = "2016-10-04T04:54:15Z"
    public_total = 0
    cursor = None
    while True:
        data = gql(REPOS_QUERY, {"login": LOGIN, "after": cursor})
        user = data["user"]
        created_at = user.get("createdAt") or created_at
        conn = user["repositories"]
        public_total = int(conn.get("totalCount") or 0)
        repos.extend(conn.get("nodes") or [])
        page = conn.get("pageInfo") or {}
        if not page.get("hasNextPage"):
            break
        cursor = page.get("endCursor")

    own_non_fork = [r for r in repos if not r.get("isFork")]
    total_stars = sum(int(r.get("stargazerCount") or 0) for r in own_non_fork)

    lang_bytes: dict[str, int] = {}
    total_commits = 0
    total_add = 0
    total_del = 0

    active_names = set()
    for r in own_non_fork:
        name = r["name"]
        active_names.add(name)
        for edge in (r.get("languages") or {}).get("edges") or []:
            lname = (edge.get("node") or {}).get("name")
            if lname:
                lang_bytes[lname] = lang_bytes.get(lname, 0) + int(edge.get("size") or 0)

        ref = r.get("defaultBranchRef")
        target = (ref or {}).get("target") or {}
        head_oid = target.get("oid")
        if r.get("isEmpty") or not head_oid:
            continue

        cached = loc_cache.get(name)
        if cached and cached.get("oid") == head_oid:
            c_cnt = int(cached.get("commits", 0))
            c_add = int(cached.get("additions", 0))
            c_del = int(cached.get("deletions", 0))
        else:
            c_cnt, c_add, c_del = walk_repo_loc(LOGIN, name)
            loc_cache[name] = {
                "oid": head_oid,
                "commits": c_cnt,
                "additions": c_add,
                "deletions": c_del,
            }
            print(f"  indexed {name}: commits={c_cnt}, +{c_add}/-{c_del}")

        total_commits += c_cnt
        total_add += c_add
        total_del += c_del

    # Prune deleted/private repos from cache
    loc_cache = {k: v for k, v in loc_cache.items() if k in active_names}
    LOC_CACHE_FILE.write_text(json.dumps(loc_cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    top_langs = [k for k, _ in sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]]

    stats = {
        "login": LOGIN,
        "created_at": created_at,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "public_repos": public_total,
        "owned_repos": len(own_non_fork),
        "stars": total_stars,
        "commits": total_commits,
        "additions": total_add,
        "deletions": total_del,
        "net_loc": max(0, total_add - total_del),
        "top_languages": top_langs,
    }
    STATS_FILE.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Saved stats:", json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
