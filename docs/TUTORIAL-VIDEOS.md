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
