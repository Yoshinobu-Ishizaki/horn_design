"""model_milano の主管抜差・F 管抜差(model_k の k_slides の写し。中管のピッチと x だけが違う)。

- 中管が乗る平面は model_k と同じ(ベルの位置が同じなので): z = PLANE_A·y + PLANE_B。
- 中管は −Y へ順に 主管 1・主管 2・F 管 1・F 管 2。芯の間隔は 50・20・50(平面の中で測る。2026-12-26 ユーザー指示)。
  主管 1 の y は、V5 の枝管(折れ角 V5_BEND)の軸の延長が主管 1 の軸と交わる所(主管補助管の L 字が一つの平面に入る。2026-12-27 ユーザー指示)。
  F 管の x・中管の長さは model_k とほぼ同じ値(仮)。頭はどちらも +X。
- 桂・外管の組み方: 桂 L10(頭側 4)、外管は管の端に 4 差し込み、中管の開いた端と管の端の隙間 1。
呼び名: 主管の中管 1(+Y 側、V5 へ)・2(吹込管へ)、F 管の中管 1(+Y 側)・2(−Y 側)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

PLANE_A = -0.06624
PLANE_B = 75.6983 - PLANE_A * 10.0
V5_BEND = 54.0  # V5 の吹込管の側の枝管の折れ角(2026-12-27 ユーザー指示)
V5_CORNER = (24.0, 34.0)  # その枝管の角の (y, z): 単弁の軸 y 35 から −11、口の階 Z 34(wing_valve と同じ。ずれると m_main_aux の解き直しで止まる)
_V5_SLOPE = math.sqrt((math.tan(math.radians(V5_BEND)) ** 2 - 1.0) / 2.0)  # 枝管の軸の、−Y へ進むときの Z の上がり(valve4_knuckle.solve_for_tilt の逆)
MAIN1_Y = (V5_CORNER[1] + _V5_SLOPE * V5_CORNER[0] - PLANE_B) / (PLANE_A + _V5_SLOPE)  # 主管の中管 1 の芯(-43.669)。枝管の軸と中管の平面の交点
PITCHES = (50.0, 20.0, 50.0)  # 主管の頭、主管 2 と F 管 1 の間、F 管の頭
HEAD_X = {"main_slide": 100.0, "f_slide": 55.23}  # 中管の頭側の端(仮)。主管は、頭の先がベルの管の外側の縁からはみ出して見えないように 120 → 110 → 100(2026-12-26 ユーザー指示。長さは 1番管の S 字で補う)
LENGTHS = {"main_slide": (45.0, 60.0), "f_slide": (45.33, 59.33)}  # 中管 1・2 の長さ。F 管は 85・99 では長すぎるので約 40 短く。その分は手前の管の直線と曲げにする(2026-12-27 ユーザー指示)
GAP = 1.0  # 中管の開いた端と、つながる管の端の間
OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 4.0, 10, 4.0


def legs(name):
    """中管 1・2 の芯の y。"""
    k = 1.0 / math.sqrt(1.0 + PLANE_A**2)
    i = 0 if name == "main_slide" else 2
    return tuple(MAIN1_Y - k * sum(PITCHES[:n]) for n in (i, i + 1))


def z_at(y):
    return PLANE_A * y + PLANE_B


def tube_end(name, i):
    """中管 i(1・2)につながる管の端: (中心, 管から中管へ入る向き)。"""
    y = legs(name)[i - 1]
    return (HEAD_X[name] - LENGTHS[name][i - 1] - GAP, y, z_at(y)), (1.0, 0.0, 0.0)


@part("milano_main_f_slides")
def slides():
    """{名前: 形}: 主管抜差・F 管抜差の中管・桂・外管・頭。"""
    import numpy as np
    from build123d import Location, Plane
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    out = {}
    on_inner = FERRULE_L - FERRULE_ON_BOW
    for name, x in HEAD_X.items():
        ys = legs(name)
        for i, (y, ln) in enumerate(zip(ys, LENGTHS[name]), start=1):
            z = z_at(y)
            out[f"{name}_inner_tube_{i}"] = Plane(origin=(x - ln, y, z), z_dir=(1, 0, 0)) * inner_tube(ln)
            out[f"{name}_ferrule_{i}"] = Plane(origin=(x + FERRULE_ON_BOW, y, z), z_dir=(-1, 0, 0)) * ferrule(FERRULE_L)
            out[f"{name}_outer_tube_{i}"] = Plane(origin=(x - on_inner, y, z), z_dir=(-1, 0, 0)) * outer_tube(ln + GAP + OUTER_INSERT - on_inner)
        p1, p2 = (np.array([x, y, z_at(y)]) for y in ys)
        w = (p2 - p1) / np.linalg.norm(p2 - p1)
        bow, _ = u_bow(float(np.linalg.norm(p2 - p1)))
        out[f"{name}_bow"] = Location(Plane(origin=tuple((p1 + p2) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, [1.0, 0.0, 0.0])))) * bow
    return out
