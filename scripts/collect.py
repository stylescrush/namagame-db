#!/usr/bin/env python3
"""ニコ生ゲーム 作者・作品データベースのデータ収集スクリプト。

対象の作者名で namagame 公式APIを検索し、公開中の全作品を取得。
あわせてニコニ・コモンズ public API から子作品登録数を取得し、
data/games.json に書き出す。GitHub Actions から日次実行される想定。

使い方: python3 scripts/collect.py [--authors "名前1,名前2"]
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "namagame-db-collector/1.0 (+https://github.com/stylescrush/namagame-db)"
SEARCH_API = "https://namagame.coe.nicovideo.jp/api/games/search"
COMMONS_API = "https://public-api.commons.nicovideo.jp/v1/works"
PAGE_SIZE = 10  # 検索APIの1ページ件数（固定）

ROOT = Path(__file__).resolve().parent.parent


def fetch_json(url: str, retries: int = 3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.loads(res.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if attempt == retries - 1:
                raise
            print(f"retry {attempt + 1}: {url} ({e})", file=sys.stderr)
            time.sleep(2 * (attempt + 1))


def search_author(name: str) -> list[dict]:
    """作者名で検索し、userName が完全一致する公開作品を全件返す。"""
    items: list[dict] = []
    offset = 0
    while True:
        q = urllib.parse.quote(name)
        url = f"{SEARCH_API}?q={q}&fields=userName&offset={offset}"
        data = fetch_json(url)["data"]
        batch = data["items"]
        for it in batch:
            if it.get("userName") == name and it.get("isPublic"):
                items.append(it)
        offset += len(batch)
        if not batch or offset >= data["totalCount"]:
            break
        time.sleep(0.3)
    return items


def children_count(lg: str) -> int | None:
    """コモンズAPIで子作品数を返す。ツリー未作成は0、取得失敗はNone。"""
    try:
        data = fetch_json(f"{COMMONS_API}/{lg}")
        node = data["data"]["node"]
        return int(node.get("childrenCount", 0))
    except Exception as e:  # noqa: BLE001
        print(f"children failed: {lg} ({e})", file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--authors", default="スタイルズ・クラッシュ,SadnessLily")
    args = ap.parse_args()
    authors = [a.strip() for a in args.authors.split(",") if a.strip()]

    games: list[dict] = []
    seen: set[int] = set()
    for name in authors:
        found = search_author(name)
        print(f"{name}: {len(found)} games")
        for it in found:
            gid = int(it["id"])
            if gid in seen:
                continue
            seen.add(gid)
            lg = f"lg{gid}"
            games.append({
                "id": gid,
                "lg": lg,
                "title": it["title"],
                "author": it["userName"],
                "authorId": it.get("userId"),
                "authorIcon": it.get("userIconUrl"),
                "icon": it.get("gameIconUrl"),
                "launchCount": it.get("launchCount", 0),
                "children": children_count(lg),
                "tags": it.get("tags", []),
                "createdAt": it.get("createdAt"),
                "updatedAt": it.get("updatedAt"),
                "url": f"https://namagame.coe.nicovideo.jp/games/{lg}",
            })
            time.sleep(0.3)

    games.sort(key=lambda g: g["id"])
    out = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "authors": authors,
        "count": len(games),
        "games": games,
    }
    dest = ROOT / "data" / "games.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {dest} ({len(games)} games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
