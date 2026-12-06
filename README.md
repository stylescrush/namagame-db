# ニコ生ゲーム 作者・作品データベース

ニコ生ゲームの作者・作品を一覧できる静的データベースです。

- 対象作者: スタイルズ・クラッシュ / SadnessLily
- データ: ニコ生ゲーム公式API（タイトル・作者・起動数・登録日時・更新日時）と
  ニコニ・コモンズ public API（子作品登録数）から毎日自動収集
- 表示: 期間（登録日時／更新日時）での絞り込み、作者・作品名・作品ID・
  起動数・子作品登録数・登録日時・更新日時での並べ替えに対応

## 仕組み

- `scripts/collect.py` が公式APIから `data/games.json` を生成する。2つの収集の合体:
  - 作者別収集: 対象作者の全作品を毎日最新の値で更新
  - ID走査: lg番号を `data/scan_state.json` の続きから毎日1000件ずつ確認し、
    公開作品を追加（lg13600に到達後は最新のIDを見回る巡回に切り替え、継続）
- データは履歴を持たない `data` ブランチに常に最新1件だけを置く
  （`scripts/publish_data.sh` が amend + force push で差し替え）。
  ページはそのデータを raw.githubusercontent.com 経由で読む
- 日次実行は Mobtaire 側の定期処理が担当（GitHub Actions のサーバーからは
  公式APIに接続できないため、ワークフローは手動実行のみ）

## ローカルで収集する場合

```sh
python3 scripts/collect.py
# 作者を変える場合: python3 scripts/collect.py --authors "名前1,名前2"
```
