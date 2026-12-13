# RC89 3商品の販売運用
RC88 7bcad7f313807f8c1d10e753af90e7426cefb3d2 の検査合格（49086155772）を起点に、3商品に共通の公開設定と管理コマンドを実装。実際のnote記事、価格、添付確認は未設定で3商品すべて準備中。
- S09-PACK-01: 14ワーク/26ページ、添付版 S09-PACK-01-RC83-official-qr-r2（980円案）
- S09-PACK-02: 10ワーク/19ページ、添付版 S09-PACK-02-R1（780円案）
- S09-PACK-03: 8ワーク/21ページ、添付版 S09-PACK-03-R1（1480円案）
価格は案のみ。実URL・価格・公開記事・添付版を運用者が確認し、docs/note-sale-input.template.json をコピーしたローカルJSONの各商品の設定を更新する。確認済み商品だけ status published、正整数 price、note.com/manabitane_jp の個別記事 noteUrl、publicationReview（checkedOn: YYYY-MM-DD, articleConfirmed:true, priceConfirmed:true, paidAttachmentConfirmed:true, attachmentRevision:商品固有の版）。未確認項目を真にしない。準備中・停止中は status preparing / paused、価格null、URL空、review null。商品間で同一記事URLは不可（別売商品を想定）。セット売りは将来別設計。node scripts/configure-note-sale.mjs --check 入力.json で3商品検査、--apply 入力.json で公開設定1ファイルのみ更新する。旧1商品用JSONは第1弾だけを変更して他2商品を維持し、重複URLを全体で検査する。販売の開始・停止・価格変更はnote側で別途行う。コマンドは投稿、決済、アップロード、ネット通信、Git操作、デプロイを行わない。認証情報・非公開URL・購入者情報・有料教材を設定に含めない。実際に設定後は新しいリリースとキャッシュ版、公開候補のテスト・公式同期・公開URL照合が必要。古いオフラインキャッシュでの即時反映は保証しない。検査は合成URLを使い実際の購入先を開かない。
