#!/usr/bin/env python3
"""ニコ生ゲーム 作者・作品データベースのデータ収集スクリプト。

2つの収集をまとめて data/games.json を更新する。

1. 作者別収集: 対象の作者名で namagame 公式APIを検索し、公開中の全作品を
   最新の値で更新する（毎日）。
2. ID走査: lg番号を data/scan_state.json の続きから --scan-count 件ずつ
   1件取得APIで確認し、公開作品を追加する（毎日少しずつ全件へ広げる）。

子作品登録数はニコニ・コモンズ public API から取得する。
GitHub Actions からはAPIに接続できない（403）ため、日次実行は
Mobtaire 側の定期処理が担当する。

使い方:
  python3 scripts/collect.py                 # 作者別のみ
  python3 scripts/collect.py --scan 100      # 作者別 + ID走査100件
  python3 scripts/collect.py --scan-only 100 # ID走査のみ
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "namagame-db-collector/1.0 (+https://github.com/stylescrush/namagame-db)"
SEARCH_API = "https://namagame.coe.nicovideo.jp/api/games/search"
GAME_API = "https://namagame.coe.nicovideo.jp/api/games"
COMMONS_API = "https://public-api.commons.nicovideo.jp/v1/works"
PAGE_SIZE = 10  # 検索APIの1ページ件数（固定）
SCAN_TARGET = 13600  # 走査の最終ID（2026-11-30時点の最大+余裕）

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "games.json"
STATE_FILE = ROOT / "data" / "scan_state.json"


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


def children_count(lg: str) -> int | None:
    """コモンズAPIで子作品数を返す。ツリー未作成は0、取得失敗はNone。"""
    try:
        data = fetch_json(f"{COMMONS_API}/{lg}")
        node = data["data"]["node"]
        return int(node.get("childrenCount", 0))
    except Exception as e:  # noqa: BLE001
        print(f"children failed: {lg} ({e})", file=sys.stderr)
        return None


def to_record(it: dict, children: int | None) -> dict:
    gid = int(it["id"])
    return {
        "id": gid,
        "lg": f"lg{gid}",
        "title": it["title"],
        "author": it["userName"],
        "authorId": it.get("userId"),
        "authorIcon": it.get("userIconUrl"),
        "icon": it.get("gameIconUrl"),
        "launchCount": it.get("launchCount", 0),
        "children": children,
        "tags": it.get("tags", []),
        "createdAt": it.get("createdAt"),
        "updatedAt": it.get("updatedAt"),
        "url": f"https://namagame.coe.nicovideo.jp/games/lg{gid}",
    }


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


def fetch_game(gid: int) -> dict | None:
    """ID指定で1作品を取得。公開作品ならAPIのitem、なければNone。"""
    req = urllib.request.Request(f"{GAME_API}/lg{gid}",
                                 headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            data = json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 404):
            return None
        raise
    it = data["data"]
    return it if it.get("isPublic") else None


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--authors", default="スタイルズ・クラッシュ,SadnessLily")
    ap.add_argument("--scan", type=int, default=0,
                    help="ID走査をこの件数だけ進める")
    ap.add_argument("--scan-only", type=int, default=0,
                    help="作者別収集をせずID走査だけをこの件数進める")
    args = ap.parse_args()

    db = load_json(DATA_FILE, {"games": []})
    games: dict[int, dict] = {g["id"]: g for g in db.get("games", [])}
    state = load_json(STATE_FILE,
                      {"nextId": 1, "target": SCAN_TARGET, "done": False})

    scan_n = args.scan_only or args.scan
    if not args.scan_only:
        authors = [a.strip() for a in args.authors.split(",") if a.strip()]
        for name in authors:
            found = search_author(name)
            print(f"{name}: {len(found)} games")
            for it in found:
                gid = int(it["id"])
                games[gid] = to_record(it, children_count(f"lg{gid}"))
                time.sleep(0.3)

    if scan_n > 0 and not state.get("done"):
        start = int(state["nextId"])
        end = min(start + scan_n - 1, int(state["target"]))
        added = 0
        for gid in range(start, end + 1):
            it = fetch_game(gid)
            if it is not None and gid not in games:
                games[gid] = to_record(it, children_count(f"lg{gid}"))
                added += 1
            elif it is not None and gid in games:
                # 既存（作者別で入った分など）は起動数だけ最新化する
                games[gid]["launchCount"] = it.get(
                    "launchCount", games[gid]["launchCount"])
                games[gid]["updatedAt"] = it.get(
                    "updatedAt", games[gid]["updatedAt"])
            time.sleep(0.2)
        state["nextId"] = end + 1
        if end >= int(state["target"]):
            state["done"] = True
        state["updatedAt"] = datetime.now(timezone.utc).isoformat()
        print(f"scan lg{start}-{end}: +{added} games "
              f"(next: lg{state['nextId']}, done: {state['done']})")

    out_games = sorted(games.values(), key=lambda g: g["id"])
    out = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "authors": [a.strip() for a in args.authors.split(",") if a.strip()],
        "count": len(out_games),
        "games": out_games,
    }
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                         encoding="utf-8")
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(f"wrote {DATA_FILE} ({len(out_games)} games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
