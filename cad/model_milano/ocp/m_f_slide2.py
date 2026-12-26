"""model_milano の F 管の 2 つめの抜差(第 1 と V4 の間。−Y へ抜く U 字。2026-12-26 ユーザー指示)。

- 第 1 の F の階の口(+X 向き、Z 17)→ f2_tube_v1: Z 17 のまま R_IN の 4 分の 1 円で −Y へ → 脚 1 → 頭 → 脚 2 → f2_tube_v4: V4 の F の口
  (右上、+X 向き、Z 34)から Z 34 のまま R_OUT の 4 分の 1 円で −Y へ向く L 字。
- 頭(ピッチ PITCH の U)は、Z 17 の脚 1 と Z 34 の脚 2 を斜めに跨ぐ。
- 桂・外管は m_slides と同じ組み方: 桂 L10(頭側 4)、外管は管の端に 4 差し込み、中管の開いた端と管の端の隙間 1。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

BORE, WALL = 12.0, 0.4
Z = (17.0, 34.0)  # 脚 1(第 1 の F の階)・脚 2(V4 の口の階)
START = (52.5, 10.0)  # 第 1 の F の階の、右の枝管の端面
PITCH = 34.0  # 頭の芯の間隔(斜め)。30 だと、1番管の U 字の下で脚 2 との隙間が 1.39 になる
LEG_X = (72.0, 72.0 + math.sqrt(PITCH**2 - (Z[1] - Z[0]) ** 2))  # 脚 1・2 の芯の x
R_IN, R_OUT = 14.5, 24.0  # R_IN は、弁の口の側の直線が 5 になる値(桂が 4 かぶる。16 では直線 3.5 で、桂が曲がりにかかっていた。2026-12-27 ユーザー指摘)
END_Y = -10.0  # 脚につながる管の端の y(両方)
INNER = 22.0  # 中管の長さ
SLIDE_GAP, OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 1.0, 4.0, 10, 4.0


def port():
    """V4 の F の口の端面の中心(外向きは +X)。"""
    import model_milano as M

    x, y = M.WING_XY["valve4"]
    return (x + 17.5, y + 10.0)


def head_y():
    """中管の頭側の端の y。"""
    return END_Y - SLIDE_GAP - INNER


def wires():
    """{名前: 芯線}。弁の口 → 抜差の管の端(+X へ出て、4 分の 1 円で −Y へ)。"""
    from build123d import Line, RadiusArc, Vector, Wire

    out = {}
    for n, (x, y), xe, z, r in (("f2_tube_v1", START, LEG_X[0], Z[0], R_IN), ("f2_tube_v4", port(), LEG_X[1], Z[1], R_OUT)):
        a, b = Vector(xe - r, y, z), Vector(xe, y - r, z)
        out[n] = Wire([Line(Vector(x, y, z), a), RadiusArc(a, b, r), Line(b, Vector(xe, END_Y, z))])
    return out


@part("milano_f_slide2")
def parts():
    """{名前: 形}: 管 2 本と、抜差の中管・桂・外管・頭。"""
    import numpy as np
    from build123d import Location, Plane
    from claude_cad.vss import variable_pipe_wall
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    out = {}
    for n, w in wires().items():
        s = np.linspace(0, w.length, 81)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    h, on = head_y(), FERRULE_L - FERRULE_ON_BOW
    for i, (x, z) in enumerate(zip(LEG_X, Z), start=1):
        out[f"f2_slide_inner_tube_{i}"] = Plane(origin=(x, h + INNER, z), z_dir=(0, -1, 0)) * inner_tube(INNER)
        out[f"f2_slide_ferrule_{i}"] = Plane(origin=(x, h - FERRULE_ON_BOW, z), z_dir=(0, 1, 0)) * ferrule(FERRULE_L)
        out[f"f2_slide_outer_tube_{i}"] = Plane(origin=(x, h + on, z), z_dir=(0, 1, 0)) * outer_tube(INNER + SLIDE_GAP + OUTER_INSERT - on)
    w = np.array([LEG_X[0] - LEG_X[1], 0.0, Z[0] - Z[1]]) / PITCH
    bow, _ = u_bow(PITCH)
    out["f2_slide_bow"] = Location(Plane(origin=(sum(LEG_X) / 2, h, sum(Z) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, [0.0, -1.0, 0.0])))) * bow
    return out
