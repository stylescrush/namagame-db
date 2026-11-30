#!/usr/bin/env bash
# data/ の最新データを、履歴を持たない data ブランチへ単一コミットで公開する。
# data ブランチは常に1コミットだけを保ち、毎回 amend + force push で差し替える。
# ローカルの data/games.json と data/scan_state.json が正で、ブランチはその写し。
# （VMが作り直された場合は data ブランチから2ファイルを data/ へ戻せば復旧できる）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MIRROR="$HOME/workspace/namagame_db_data"
if [ ! -d "$MIRROR/.git" ]; then
  git clone -q --branch data https://github.com/stylescrush/namagame-db.git "$MIRROR"
fi
cd "$MIRROR"
git fetch -q origin data
git reset -q --hard origin/data
mkdir -p data
cp "$ROOT/data/games.json" "$ROOT/data/scan_state.json" data/
git add data/games.json data/scan_state.json
if git diff --cached --quiet; then
  echo "no data changes"
  exit 0
fi
git -c user.name="stylescrush" -c user.email="stylescrush@users.noreply.github.com" \
  commit -q --amend -m "Latest games data"
git push -q --force origin data
echo "published data branch"
