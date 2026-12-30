"""Hop の B♭ 管の戻り: 第 3 の 2 階左上(−X)→ U 字の抜差(頭は −X)→ 第 1〜3 の外管の −Z 側を +X へ横切る → L 字 → 第 4 の 1 階右下。

2026-12-30 ユーザー指示「一旦 −X に出たら U 字の抜差にして 1・2・3 の外管の下を横断させる。Alexander 303 のように」。「下」は −Z 側(同日、本人に確認)。直線の y は、U 字のピッチで、+Z から見て第 2 の外管のリング(y −48〜−52.5)に被らない所にする(同日の指示)。
U 字は、2 本の脚を通る 1 つの平面の中。L 字も、直線と第 4 の枝管の軸を通る 1 つの平面の中。抜いたときの隙間は tools/pull_check.py。
"""

from __future__ import annotations

import model202702  # noqa: F401
from shape_cache import memo, part

V3_PORT = (-52.5, 10.0, 34.0)  # 第 3 の 2 階左上の枝管の端面(−X 向き)
LINE_Y, LINE_Z = -38.0, 0.6  # 横切る直線。第 1〜3 の外管(芯 z 17、外径 13.6)の −Z 側
LENGTHS = (26.0, 26.0)  # 中管。外管に入る長さはこれより 6 短い
CORNER = (90.0, 14.5, 9.0)  # 第 4 の手前の L 字(角度, R, ease)


def ends():
    """抜差の頭の継ぎ目 2 つ(第 3 の側、第 4 の側)。"""
    import p_slides as S

    x = V3_PORT[0] - S.GAP - LENGTHS[0]
    return [(x, *V3_PORT[1:]), (x, LINE_Y, LINE_Z)]


def pitch():
    return ((V3_PORT[1] - LINE_Y) ** 2 + (V3_PORT[2] - LINE_Z) ** 2) ** 0.5


@memo("hop_bb_line")
def line():
    """抜差の先の管の端 → 第 4 の枝管の口。"""
    import h_route as R
    import h_valve4
    import numpy as np
    import p_returns
    import p_slides as S

    q, a = h_valve4.port("bb")
    leg = float((LINE_Y - q[1]) / a[1])
    c = q + leg * a  # 直線と枝管の軸の交点
    if abs(c[2] - LINE_Z) > 1e-6:
        raise ValueError(f"枝管の軸が直線と交わらない({c})")
    f, w = p_returns._span(CORNER)
    p = np.array([ends()[1][0] + LENGTHS[1] + S.GAP, LINE_Y, LINE_Z])
    r = R.chain(p, (1, 0, 0), [float(c[0] - f - p[0]), (*CORNER, tuple(-a)), leg - w])
    if np.linalg.norm(np.array(r["end"]) - q) > 1e-3:
        raise ValueError(f"B♭ 管の戻り: 端が合わない({r['end']}, {q})")
    return r | {"corner": c.tolist(), "straights": [float(c[0] - f - p[0]), leg - w]}


def wire():
    import h_route

    return h_route.wire(line())


@part("hop_bb_return")
def parts():
    import p_route
    import p_slides

    return p_slides.fit("bb_slide", ends(), (-1.0, 0.0, 0.0), LENGTHS) | {"bb_return_tube": p_route.tube(wire())}


def length():
    """第 3 の枝管の端面から第 4 の枝管の端面まで(抜差は差し込んだ姿)。"""
    import p_slides as S
    from ubows import LEG, u_bow

    return 2 * S.GAP + sum(LENGTHS) + u_bow(pitch(), with_solid=False)[1]["curve_len"] + 2 * LEG + line()["length"]
