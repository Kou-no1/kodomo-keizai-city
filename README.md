# こども経済シティ

まなびたね / S09 — v1.0.0-rc.3 公開候補。

家計・買い物・店舗経営・銀行・行政予算・物流・街全体の経済循環・経済調査・国際交易の9モードと、学年別おすすめを収録。数値は架空の学習モデルであり、実際の税制・金融商品・相場ではありません。

## 起動

`python -m http.server 8000` でルートを配信し、`http://localhost:8000/` を開く。ビルド不要。

## 検証

- `node --test tests/*.test.mjs`：アプリ用92項目。販売教材の内部12項目は別管理。
- `python -m pip install playwright==1.57.0`、`python -m playwright install chromium webkit`：ブラウザ試験用。
- `python tests/pwa_http_qa.py`：実HTTP・永続保存・別タブ保存競合・オフライン再起動。
- `python tests/device_http_qa.py`：PC・Android相当・iPhone相当の3環境で各44入口、保存・レイアウト・操作領域を確認。
- 2026-12-10、コミット `ef237429` の [push CI](https://github.com/Kou-no1/kodomo-keizai-city/actions/runs/48449743122) と [PR CI](https://github.com/Kou-no1/kodomo-keizai-city/actions/runs/48449749314) はともに成功。80/80と132/132入口、実HTTPのPWA試験が合格。物理端末や配信先HTTPSでの検証を意味しない。新しいコミットは別にCIを確認する。
- [実機確認表](docs/DEVICE-QA.md)・[学年別カリキュラム対応表](docs/CURRICULUM-REVIEW.md)・[授業活用ガイド](docs/TEACHER-GUIDE.md)。公開前に教員による査読と管理者承認を行う。

RC2：主なことば127語の任意ふりがな（見出し・説明文・学習カード等）、画面の題名と操作説明の端末内日本語読み上げ、入力途中を維持するふりがな切替を追加。全文ルビや実機の音声品質は未検証。外部の音声サービスや個人メモの読み上げは使用しない。RC2の試験結果は対象コミットのCIを確認する。

RC3：先生向けの独立授業デモ（teacher.html）を追加。5テーマ・16条件、予想と結果の切替、比較、発問、大きく表示。端末の学習記録にアクセスしない一時的な画面。PWAキャッシュ対象。自動試験の追加結果は対象コミットのCIを参照。

販売用教材本編、画像原本、内部資料は含めません。正式公開・販売は未実施です。

学習記録は端末内に保存し、JSONでバックアップできます。配信URLを変える前に記録をエクスポートしてください。学年別コースは独自のおすすめであり、正式な単元配当の保証ではありません。[学習内容・参考資料](docs/CONTENT.md)を参照してください。
