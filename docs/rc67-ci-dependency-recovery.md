# RC67 — CI環境エラー対策
RC66 run 48954478615: Node、Chromiumの3プロファイル、Chromium/WebKitの旧版更新、動画確認サイトの7ジョブ成功。WebKit browser-smokeはアプリ検査前の依存関係インストールで packages.microsoft.com/ubuntu/24.04/prod が403を返して失敗。配布候補作成はスキップ。失敗ジョブの再実行を要求済み。
一時的なGitHub-hosted Linux runnerのみ、該当URLを含む専用Microsoft prod aptソースファイルを無効化し、依存関係・ブラウザー導入を最大3回まで試す。テスト実行は再試行せず失敗を隠さない。公開環境・学習モデルは変更しない。RC68のブランチで全回帰を実行する。
