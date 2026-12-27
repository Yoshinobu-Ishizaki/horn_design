"""Pine の主管抜差・F 管抜差。ピッチと中管の長さは Dahlia と同じ(2026-12-27 ユーザー指示)。

- 中管は主管頭平面に乗せ、−Y へ順に 主管 1・主管 2・F 管 1・F 管 2。芯の間隔は 40・24・65(平面の中で測る)。頭はどちらも +X。
- 位置も Dahlia と同じ。ただしベルを +Y へ 10 動かしたので、平面ごと +Y へ 10 動かした(ベルとの位置関係は変わらない)。
- 桂・外管の組み方(fit)は model_milano の m_slides と同じ: 桂 L10(頭側 4)、外管は管の端に 4 差し込み、中管の開いた端と管の端の隙間 1。
"""

from __future__ import annotations

import math

import model202701  # noqa: F401  (import のパスを足す)
from shape_cache import part

SHIFT_Y = 10.0  # ベルの Y の移動(−60 → −50)
PLANE_A = -0.06624
PLANE_B = 75.6983 - PLANE_A * SHIFT_Y  # z = PLANE_A·y + PLANE_B
MAIN1_Y = -29.853 + SHIFT_Y  # 主管の中管 1 の芯(model202611 の main_slide の worklog #9)
PITCHES = (40.0, 24.0, 65.0)  # 主管の頭、主管 2 と F 管 1 の間、F 管の頭
HEAD_X = {"main_slide": 121.297, "f_slide": 57.5}  # 中管の頭側の端。F 管は、頭の頂点が Dahlia と同じ x 95 になる値
LENGTHS = {"main_slide": (39.0, 54.0), "f_slide": (50.0, 65.0)}  # 中管 1・2 の長さ
GAP = 1.0
OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 4.0, 10, 4.0


def fit(name, ends, d, lengths):
    """{名前: 形}: 抜差 1 組の中管・桂・外管・頭。ends: 中管 1・2 と頭の継ぎ目の芯、d: 頭の向き(単位ベクトル)、lengths: 中管の長さ。"""
    import numpy as np
    from build123d import Location, Plane
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    d = np.array(d, float)
    out, on_inner, back = {}, FERRULE_L - FERRULE_ON_BOW, tuple(-d)
    ps = [np.array(p, float) for p in ends]
    for i, (p, ln) in enumerate(zip(ps, lengths), start=1):
        out[f"{name}_inner_tube_{i}"] = Plane(origin=tuple(p), z_dir=back) * inner_tube(ln)
        out[f"{name}_ferrule_{i}"] = Plane(origin=tuple(p + FERRULE_ON_BOW * d), z_dir=back) * ferrule(FERRULE_L)
        out[f"{name}_outer_tube_{i}"] = Plane(origin=tuple(p - on_inner * d), z_dir=back) * outer_tube(ln + GAP + OUTER_INSERT - on_inner)
    w = ps[1] - ps[0]
    pitch = float(np.linalg.norm(w))
    out[f"{name}_bow"] = Location(Plane(origin=tuple((ps[0] + ps[1]) / 2), x_dir=tuple(w / pitch), z_dir=tuple(np.cross(w / pitch, d)))) * u_bow(pitch)[0]
    return out


def legs(name):
    """中管 1・2 の芯の (y, z)。"""
    k = 1.0 / math.sqrt(1.0 + PLANE_A**2)
    i = 0 if name == "main_slide" else 2
    ys = [MAIN1_Y - k * sum(PITCHES[:n]) for n in (i, i + 1)]
    return [(y, PLANE_A * y + PLANE_B) for y in ys]


def tube_end(name, i):
    """中管 i(1・2)につながる管の端: (中心, 管から中管へ入る向き)。"""
    return (HEAD_X[name] - LENGTHS[name][i - 1] - GAP, *legs(name)[i - 1]), (1.0, 0.0, 0.0)


@part("pine_main_f_slides")
def slides():
    """{名前: 形}: 主管抜差・F 管抜差。"""
    out = {}
    for n, x in HEAD_X.items():
        out |= fit(n, [(x, *q) for q in legs(n)], (1.0, 0.0, 0.0), LENGTHS[n])
    return out
