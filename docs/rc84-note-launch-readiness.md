# RC84 — note販売開始前の印刷見本と購入導線
RC83 main b4407bf0c788a11812bbc645659a32cb2f5074d6 / Actions 48976844066 9/9、両サイト公開成功。公式ガイド最終検査 48985333213 合格。
無料見本HTMLの紙面内リンク・表示URL・QRコード（1、2ページ目）を https://manabitane.jp/kodomo-keizai-city/index.html?worksheet=S09-W01 に統一。上部のアプリ体験リンクは同一配信元でのオフライン利用のため相対URLのまま。QRは静的SVG、外部サービスなし。A4印刷CSSを調整し、Chromiumの実際のPDF出力が3ページであり公式リンクの注釈が含まれることを検査する。旧PDFの直URLは変更しない。販売用PDF本体は公開GitHubに置かない。
価格案980円は実価格ではないので PRODUCT.price は null。購入ボタンを出す条件は status published、実際の正の整数価格、固定した note.com/manabitane_jp の個別記事URL、確認日、記事・価格・購入者限定添付の運用者チェック、添付版 PACK_REVISION（S09-PACK-01-RC83-official-qr）の一致。販売を停止する場合 status paused、リンクを非表示にする。これらのチェックは運用者の申告でありnote側との自動照合ではない。
販売開始手順：noteの下書きに最新版原稿を入れ、無料部分と有料ラインを確認。購入者限定ZIPを有料部分にのみ添付、無料見本は無料部分から案内。公開後、別ブラウザ・ログアウト状態で記事タイトル・価格・有料ライン・添付の非公開を確認。実URLと価格をPRODUCTへ設定し、publicationReview に checkedOn（YYYY-MM-DD）, articleConfirmed:true, priceConfirmed:true, paidAttachmentConfirmed:true, attachmentRevision:PACK_REVISION を設定。テストを実行し、両リポジトリの配布ハッシュが一致したことを確認してから公開。noteアカウント名変更時は固定名を確認・更新。未確認時は準備中のまま。アプリの3保存キーと決済なしの設計を維持。
RC84の品質検査・紙の実印刷は未確定。本番RC83には変更なし。
販売開始時にテストの準備中専用アサーションを書き換える必要がないよう、設定状態に応じたUI検査にする。販売中のリンクはテスト中に開かない。QRのリポジトリ上の45×45マトリクスは生成元と照合し、OpenCVで公式URLをデコード確認済み（実紙での読み取りは未確認）。
