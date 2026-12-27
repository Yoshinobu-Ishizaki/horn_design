"""model_milano の F 管の、第 1 と V4 をつなぐ、−Y へ折り返すループ(抜差にはしない。2026-12-27 ユーザー指示)。

- 第 1 の F の階の口(+X 向き、Z 17)→ 直線 STRAIGHT → R_IN の 4 分の 1 円で −Y へ → 直線 LEG → 半円(ピッチ PITCH、Z 17 と Z 34 を斜めに跨ぐ)
  → +Y へ直線 → 4 分の 1 円 → 直線 STRAIGHT → V4 の F の口(右上、+X 向き、Z 34)。
- 半円の両側の直線を SPLIT で分け、L 字管 2 本(f2_tube_v1・f2_tube_v4)と U の頭(f2_bow。両端に直線 SPLIT)にして、桂(m_ferrules)でつなぐ(2026-12-27 ユーザー指示)。
- V4 の側の L 字管の直線の上を 2番管が斜めに越え、0.2 の隙間で半田付けする(m_branch1 がこの距離に合わせて解く)。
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
LEG, SPLIT = 10.0, 5.0  # 半円の前の直線と、半円の側に残す長さ(2026-12-27 ユーザー指示)
PITCH = 29.5  # 半円の芯の間隔(斜め)


def port():
    """V4 の F の口の端面の中心(外向きは +X)。"""
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve4"]
    return (x + 17.5, y + 10.0, W.Z)


def corners():
    """(第 1 の側の直線の x, V4 の側の直線の x, 半円の始まりの y)。"""
    xa = START[0] + STRAIGHT + R_IN
    return xa, xa + math.sqrt(PITCH**2 - (port()[2] - START[2]) ** 2), START[1] - R_IN - LEG


def joints():
    """L 字管と U の頭の継ぎ目の中心: (第 1 の側, V4 の側)。管軸はどちらも Y。"""
    xa, xb, yb = corners()
    return (xa, yb + SPLIT, START[2]), (xb, yb + SPLIT, port()[2])


def edges():
    """芯線の辺(第 1 → V4)。{部品名: [辺]}"""
    from build123d import Edge, Line, RadiusArc, Vector

    (x1, y1, z1), (x2, y2, z2) = START, port()
    xa, xb, yb = corners()
    rb = xb - x2 - STRAIGHT  # V4 の側の曲げ半径
    a, b = Vector(xa, yb, z1), Vector(xb, yb, z2)
    ja, jb = (Vector(*p) for p in joints())
    return {"f2_tube_v1": [Line((x1, y1, z1), (xa - R_IN, y1, z1)), RadiusArc((xa - R_IN, y1, z1), (xa, y1 - R_IN, z1), R_IN), Line((xa, y1 - R_IN, z1), ja)],
            "f2_bow": [Line(ja, a), Edge.make_three_point_arc(a, (a + b) / 2 - Vector(0, PITCH / 2, 0), b), Line(b, jb)],
            "f2_tube_v4": [Line(jb, (xb, y2 - rb, z2)), RadiusArc((xb, y2 - rb, z2), (xb - rb, y2, z2), -rb), Line((xb - rb, y2, z2), (x2, y2, z2))]}


def wire():
    """芯線(第 1 → V4)の全体。"""
    from build123d import Wire

    return Wire([e for es in edges().values() for e in es])


@part("milano_f2_tube")
def parts():
    """{名前: 形}: L 字管 2 本と U の頭(内径 12、板厚 0.4)。"""
    import numpy as np
    from build123d import Wire
    from claude_cad.vss import variable_pipe_wall

    out = {}
    for n, es in edges().items():
        w = Wire(es)
        s = np.linspace(0, w.length, 41)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    return out
