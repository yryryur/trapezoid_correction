# trapezoid_correction
台形補正ツール.createdbyclaudAI

## 必要環境
- Python 3.8以上
- `pip install -r requirements.txt` 相当として `Pillow` が必要です(`setup.py` 参照)
- **ImageMagick** (`magick` コマンド)がインストールされ、PATHが通っている必要があります
  (未インストールの場合は https://imagemagick.org/script/download.php などから導入してください)

## 実装メモ
以前はOpenCV(`cv2.getPerspectiveTransform`/`warpPerspective`)で透視変換を行っていましたが、
EXIF自動回転やBGR/カラースペースの取り違え、読み書き時の意図しない再エンコードを避けるため、
実際の変換処理はすべてImageMagickの`magick -distort Perspective`コマンドに置き換えました
(`my_module/trapezoid_core.py` で変換コマンドを組み立て、`my_module/magick_utils.py` が
`magick` の実行を担当します)。

なお、透視変換自体は出力画素ごとに元画像を補間(リサンプリング)する処理のため、
ツールを変えても画素値は必ず変化します(cropのような「無変質」な処理ではありません)。
