# ニコ生ゲーム 作者・作品データベース

ニコ生ゲームの作者・作品を一覧できる静的データベースです。

- 対象作者: スタイルズ・クラッシュ / SadnessLily
- データ: ニコ生ゲーム公式API（タイトル・作者・起動数・登録日時・更新日時）と
  ニコニ・コモンズ public API（子作品登録数）から毎日自動収集
- 表示: 期間（登録日時／更新日時）での絞り込み、作者・作品名・作品ID・
  起動数・子作品登録数・登録日時・更新日時での並べ替えに対応

## 仕組み

- `scripts/collect.py` が公式APIから `data/games.json` を生成
- GitHub Actions（`.github/workflows/update.yml`）が毎日 06:30 JST に実行し、
  変化があれば自動コミット
- GitHub Pages が `index.html` を公開し、ブラウザ側で JSON を読んで描画

## ローカルで収集する場合

```sh
python3 scripts/collect.py
# 作者を変える場合: python3 scripts/collect.py --authors "名前1,名前2"
```
