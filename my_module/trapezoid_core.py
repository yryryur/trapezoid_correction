"""
台形補正(透視変換)のGUI非依存ロジック。

注意: cropと違い、透視変換は出力画素ごとに元画像の非整数座標を補間(リサンプリング)
する処理のため、どのツールを使っても画素値は変化する(無変質にはできない)。
ここではOpenCV特有の落とし穴(EXIF自動回転・BGR/カラースペースの取り違え・
不要な再エンコード)を避けるため、変換の実行自体はImageMagickの
`-distort Perspective` に行わせる。Python側は座標計算のみを行う。
"""

from __future__ import annotations

import math
from typing import List, Tuple


def compute_square_size(points: List[Tuple[float, float]]) -> int:
    """4点間の最大距離を求め、出力する正方形の一辺の長さ(整数)として返す。"""
    if len(points) != 4:
        raise ValueError("4点を指定してください")
    distances = []
    for i in range(4):
        for j in range(i + 1, 4):
            x1, y1 = points[i]
            x2, y2 = points[j]
            distances.append(math.hypot(x2 - x1, y2 - y1))
    return int(max(distances))


def build_perspective_distort_args(
    input_path: str,
    output_path: str,
    src_points: List[Tuple[float, float]],
    size: int,
    bg_color: str = "black",
) -> List[str]:
    """
    1つの `magick` 呼び出しで完結する引数リストを組み立てる。
    src_points(時計回り4点, 元画像座標系)を (0,0),(size,0),(size,size),(0,size)
    の正方形へ透視変換する。
    """
    if len(src_points) != 4:
        raise ValueError("4点を指定してください")

    dst_points = [(0, 0), (size, 0), (size, size), (0, size)]
    pairs = []
    for (sx, sy), (dx, dy) in zip(src_points, dst_points):
        pairs.append(f"{sx},{sy} {dx},{dy}")
    control_points = "  ".join(pairs)

    return [
        input_path,
        "-background", bg_color,
        "-virtual-pixel", "background",
        "-set", "option:distort:viewport", f"{size}x{size}+0+0",
        "-distort", "Perspective", control_points,
        "-crop", f"{size}x{size}+0+0",
        "+repage",
        output_path,
    ]
