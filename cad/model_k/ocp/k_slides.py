"""model_k の主管抜差・F 管抜差(2026-12-24)。

- 中管が乗る平面(主管頭平面)は model202611(Dahlia)と同じ z = −0.06624·y + 75.6983(ユーザー指示)。ベルに対して決めた平面なので、
  ベルの曲げの中心を (5, −60) → (5, −50) に動かした分、+Y へ 10 ずらす: z = PLANE_A·(y − 10) + 75.6983。
- 主管抜差と F 管抜差の頭のピッチは 60、主管の −Y 側と F 管の +Y 側の中管のピッチは 17(暫定。どちらもユーザー指示)。model_horner と同じ並び。
- y は主管補助管がまっすぐ入れるように、x は model_horner の位置から決めた(仮)。主管の頭は +X、F 管の頭は −X。
- 桂・外管は model_a103 の slides.outer_ferrules と同じ組み方: 桂 L10(頭側 4)、外管は管の端に 4 差し込み、中管の開いた端と管の端の隙間 1。
呼び名: 主管の中管 1(+Y 側、主管補助管へ)・2(吹込管へ)、F 管の中管 1(+Y 側、第 4 から)・2(−Y 側、第 1 へ)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

PLANE_A = -0.06624
PLANE_B = 75.6983 - PLANE_A * 10.0  # z = PLANE_A·y + PLANE_B
PITCH, BETWEEN = 60.0, 17.0
MAIN1_Y = -30.0  # 主管補助管が、折れたあと一直線に入れる所(horner の 0 を中心のずれの分だけ動かした −15 では、第 1 の回転子の場所をよけて S 字になる)
MAIN_HEAD_X, F_HEAD_X = 108.0, -20.0  # 中管の頭側の端(主管: 頭の先 x 150 がベルの細い側の外形の中に収まる。F: horner の −15 を中心のずれ −5 の分)
LENGTHS = {"main_slide": (30.0, 45.0), "f_slide": (55.0, 40.0)}  # 中管 1・2 の長さ(model_a103・horner と同じ)
GAP = 1.0  # 中管の開いた端と、つながる管の端の間
OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 4.0, 10, 4.0
HEAD = {"main_slide": (MAIN_HEAD_X, 1.0), "f_slide": (F_HEAD_X, -1.0)}  # 頭側の端の x、頭の向き


def legs(name):
    """中管 1・2 の芯の y。芯の距離は平面の中で測る。"""
    k = 1.0 / math.sqrt(1.0 + PLANE_A**2)
    y = MAIN1_Y - (0.0 if name == "main_slide" else (PITCH + BETWEEN) * k)
    return y, y - PITCH * k


def z_at(y):
    return PLANE_A * y + PLANE_B


def tube_end(name, i):
    """中管 i(1・2)につながる管の端: (中心, 管から中管へ入る向き)。"""
    x, sgn = HEAD[name]
    y = legs(name)[i - 1]
    return (x - sgn * (LENGTHS[name][i - 1] + GAP), y, z_at(y)), (sgn, 0.0, 0.0)


def axes(name, step=2.0):
    """障害物用の芯線の点列: 2 本の中管・外管(管の端まで)と、頭(半円で近似)。"""
    import numpy as np

    x, sgn = HEAD[name]
    (y1, y2), pts = legs(name), []
    for y, ln in zip((y1, y2), LENGTHS[name]):
        pts += [(x - sgn * s, y, z_at(y)) for s in np.arange(-5.0, ln + GAP, step)]
    c, r = (y1 + y2) / 2, (y1 - y2) / 2
    pts += [(x + sgn * (5.0 + r * math.sin(t)), c + r * math.cos(t), z_at(c + r * math.cos(t))) for t in np.linspace(0, math.pi, 40)]
    return np.array(pts)


@part("k_slides")
def slides():
    """{名前: 形}: 主管抜差・F 管抜差の中管・桂・外管・頭。"""
    import numpy as np
    from build123d import Location, Plane
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    out = {}
    for name, (x, sgn) in HEAD.items():
        ys = legs(name)
        a = -sgn  # 頭 → 開いた端
        on_inner = FERRULE_L - FERRULE_ON_BOW
        for i, (y, ln) in enumerate(zip(ys, LENGTHS[name]), start=1):
            z = z_at(y)
            out[f"{name}_inner_tube_{i}"] = Plane(origin=(x + a * ln, y, z), z_dir=(sgn, 0, 0)) * inner_tube(ln)
            out[f"{name}_ferrule_{i}"] = Plane(origin=(x - a * FERRULE_ON_BOW, y, z), z_dir=(a, 0, 0)) * ferrule(FERRULE_L)
            out[f"{name}_outer_tube_{i}"] = Plane(origin=(x + a * on_inner, y, z), z_dir=(a, 0, 0)) * outer_tube(ln + GAP + OUTER_INSERT - on_inner)
        p1, p2 = (np.array([x, y, z_at(y)]) for y in ys)
        w = (p2 - p1) / np.linalg.norm(p2 - p1)
        bow, _ = u_bow(float(np.linalg.norm(p2 - p1)))
        out[f"{name}_bow"] = Location(Plane(origin=tuple((p1 + p2) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, [sgn, 0.0, 0.0])))) * bow
    return out
