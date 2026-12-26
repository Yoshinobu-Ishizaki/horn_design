"""model_milano の F 管の、第 1 と V4 をつなぐ U 字管(−Y へ折り返す 1 本の管。抜差にはしない。2026-12-27 ユーザー指示)。

- 第 1 の F の階の口(+X 向き、Z 17)→ 直線 STRAIGHT → R_IN の 4 分の 1 円で −Y へ → 半円(ピッチ PITCH、Z 17 と Z 34 を斜めに跨ぐ)
  → +Y へ → 4 分の 1 円 → 直線 STRAIGHT → V4 の F の口(右上、+X 向き、Z 34)。
- 全長は、+X 向きの抜差にしたとき(140.2)より長くしない(ユーザー指示)。半円は脚 1 の曲げの終わりからすぐ始め、余分な直線を入れない。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

BORE, WALL = 12.0, 0.4
START = (52.5, 10.0, 17.0)  # 第 1 の F の階の、右の枝管の端面
STRAIGHT = 5.0  # 両端の直線(桂が 4 かぶる)
R_IN = 14.5  # 第 1 の側の曲げ
PITCH = 29.5  # 半円の芯の間隔(斜め)


def port():
    """V4 の F の口の端面の中心(外向きは +X)。"""
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve4"]
    return (x + 17.5, y + 10.0, W.Z)


def wire():
    """芯線(第 1 → V4)。"""
    from build123d import Edge, Line, RadiusArc, Vector, Wire

    (x1, y1, z1), (x2, y2, z2) = START, port()
    xa = x1 + STRAIGHT + R_IN
    xb = xa + math.sqrt(PITCH**2 - (z2 - z1) ** 2)
    yb, rb = y1 - R_IN, xb - x2 - STRAIGHT  # 半円の始まりの y、V4 の側の曲げ半径
    a, b = Vector(xa, yb, z1), Vector(xb, yb, z2)
    return Wire([Line((x1, y1, z1), (xa - R_IN, y1, z1)), RadiusArc((xa - R_IN, y1, z1), a, R_IN),
                 Edge.make_three_point_arc(a, (a + b) / 2 - Vector(0, PITCH / 2, 0), b),
                 Line(b, (xb, y2 - rb, z2)), RadiusArc((xb, y2 - rb, z2), (xb - rb, y2, z2), -rb), Line((xb - rb, y2, z2), (x2, y2, z2))])


@part("milano_f2_tube")
def parts():
    """{名前: 形}: U 字管(内径 12、板厚 0.4)。"""
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    w = wire()
    s = np.linspace(0, w.length, 81)
    return {"f2_tube": variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]}
