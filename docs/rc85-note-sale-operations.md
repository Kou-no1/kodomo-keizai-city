# RC85 — note販売運用の一元化
RC84本番 ef4147901ce6f747dd54ef7a97182300d11f10be、全9ジョブ合格49032520736、公式公開検査49058264881合格。RC85では公開販売設定を learning-pack-sale-config.mjs へ分離し、商品情報・学習モデルを編集せず設定できるようにした。
現時点の設定 preparing、価格null、記事URL空、確認情報null。販売開始は未実施。記事の公開URLと確定価格、購入者限定添付の確認が揃うまで販売中にしない。
管理者/Codex手順:
1. noteで実際の記事を公開し、ログアウト状態のページと編集画面で記事・価格・有料ライン・購入者限定ZIP（S09-PACK-01-RC83-official-qr）を確認する。
2. docs/note-sale-input.template.json を作業用の別ファイルにコピー。status published、price 実際の整数価格、noteUrl 実記事URL、publicationReview に checkedOn / articleConfirmed / priceConfirmed / paidAttachmentConfirmed / attachmentRevision を設定。詳細は docs/rc84-note-launch-readiness.md。未確認のフラグを真にしない。
3. node scripts/configure-note-sale.mjs --check /path/to/input.json で確認（書き込み・ネット通信なし）。node scripts/configure-note-sale.mjs --apply /path/to/input.json はローカルの公開設定1ファイルだけを更新し、他ファイル・本番を変更しない。
4. 状態に合わせた既存のテストと配布検査を実行し、新しい版のキャッシュと検査ワークフローを同期して候補ブランチへ。合格後、公式サイトへの配布ハッシュ同期とHTTPS照合を行う。価格や販売状態変更も同じ手順。購入リンクは実際のnote記事以外に向けない。
一時停止: status paused、price null、noteUrl 空、publicationReview null。note側の販売停止は別途行う。古いオフラインキャッシュの即時削除やnote側の販売状態を保証しない。再開には実記事・価格・添付版の再確認が必要。
管理コマンド自体にネット通信、noteへの投稿、アカウント認証、git push、デプロイ、決済、児童記録の操作はない。入力には非公開URL、アカウント情報、購入者情報、教材ファイルを含めない。RC85は候補ブランチで検査する。

> RC86以降は改訂版R2の添付識別子 `S09-PACK-01-RC83-official-qr-r2` を使用します。最新手順は `docs/rc86-note-pack-r2.md` を確認してください。上記はRC85時点の記録です。

> RC89以降の3商品一括設定は `docs/rc89-three-pack-sale-operations.md` を参照。旧1商品用JSONの適用は第1弾だけを変更し、第2・3弾を維持します。
