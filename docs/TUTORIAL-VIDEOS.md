# RC27 使い方動画の制作工程（S09）
3本の確認用動画。実際のローカルHTTPアプリを、新規の隔離されたChromiumブラウザで操作する。画面キャプチャを順に切り替え、操作対象の枠と画面下のテロップを付ける。無音・BGMなし、1280×720 H.264 24fps。映像を偽造した画面案ではない。撮影用データは架空のみ、外部サイトを読み込まない。本番や既存記録は使わない。
| ID | 内容 | 長さ | シーン |
|---|---|---:|---:|
| first-shopping | 20Cのおつかい | 34秒 | 6 |
| glossary | 利益の図鑑・売上との比較 | 29秒 | 5 |
| teacher-demo | 物流の授業デモ | 34秒 | 6 |

台本は tutorial-catalog.json を正本とする。VTTと画面に焼き込んだテロップは同じ文言。台本・動画・ポスター・VTT・preview-index.json（SHA-256、版、時間、解像度）を生成する。アプリのガイドは動画未登録であることを明示し、文章の手順だけ表示。動画はCIの確認用成果物（14日保持）であり、アプリのキャッシュにMP4を追加しない。YouTube等の外部公開なし。

## ローカル制作（Linux）
- Python 3.12、ffmpeg/ffprobe、fonts-noto-cjk、Pillow、Playwright Chromium。
- python -m pip install Pillow==12.3.0 playwright==1.57.0
- python -m playwright install chromium
- python scripts/render_tutorial_previews.py --output qa-video
- 空の出力フォルダを指定。台本と実画面の操作・既存モデルの結果の一致、動画の形式・長さを検査。
- 成果物の全テロップを目視し、画面の操作対象と一致、文字切れ、デコード、音声なし、数値の正確性、実機での見やすさを確認する。レビュー済みになってからWeb向けの登録を別工程で行う。動画を生成したことと登録・公開・実機確認を混同しない。

## RC28 目視・再生受入
RC27 CI 48687257353 / artifact 16475385641 のZIPを取得。SHA-256は b9f0ef5e845f09b3d4f3fbbaf7cb9e2aac89f7fb150d2a5ec35665434c6598e7。全13ファイルを取得、台帳の12ファイルのSHAとサイズ一致、3動画をffprobe・全デコード、17シーンの中点を目視。操作とテロップが一致（静止画面切替式であり連続録画ではない）。画面の一部をスクロールして撮影するため、画面全体は常時見えない。独立した教員査読・物理端末は未実施。docs/TUTORIAL-REVIEWED.json は目視した9媒体ファイルの固定台帳。

`python scripts/prepare_tutorial_bundle.py --source <展開したRC27成果物> --output <空のフォルダ> --mode reviewed` で一致した素材のみ使い、独立した再生可能アプリを作る。`--media-only` は素材とmanifestだけ。CIで新たに生成した素材は `--mode preview` で別の確認用パックにする。リポジトリの既定 `tutorial-media.json` は未登録。実動画を保存したアプリだけ再生ボタンが現れる。動画は初期キャッシュ対象外で、ネットワーク失敗時は文章へ。MP4に日本語テロップ焼込み済、VTTは別素材。外部埋込みや自動再生なし。CIは読み取り権限のままで、本番の公開・リポジトリへの動画自動pushは行わない。
