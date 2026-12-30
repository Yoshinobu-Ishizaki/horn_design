"""Hop の F 管: 第 4 の 2 階右下 → 右を回って下へ → 左右へ折り返す → F 管抜差 → 左を上って第 3 の 1 階左上(2026-12-30 ユーザー指示)。

水を抜きやすいように、周回するループは作らない。左を向く折り返し(水がたまる所)は、必ず 2 つの抜差(右向き)の間に 1 つずつにする。
どちらかの抜差を抜けば、その左右の水が管の口から出る。
 1. f_tube_1: 枝管(+X)→ 右の U 字 → −X へ(y RUN_Y[0])→ 左の U 字 → +X へ(RUN_Y[1])。1番管・2番管の −Z 側、第 1〜3 の抜差の頭の +Z 側の、高さ Z_LOW の層。
 2. f_aux_slide: 補助の抜差。頭は +X。ピッチ 34。
 3. f_tube_2: −X へ(RUN_Y[2])→ 左の U 字で上の層へ → F 管抜差の中管 2。
 4. F 管抜差(p_slides)と、左を上る管(p_f3_tube)は Pine と同じ。
U 字はどれも 1 つの平面の中。1 の左の U 字と 2 の頭は、ベルの内側の円の中心の x について左右対称に置き、その幅で F 管の全長を合わせる。寸法は仮で、隙間は計算していない。
"""

from __future__ import annotations

import model202702
from shape_cache import memo, part

F_MINUS_BB = 3695.1 - 2754.0  # F 管と B♭ 管の全長の差(ほかのモデルと同じ)
Z_LOW = 50.0  # 下の層の高さ
RUN_Y = (-88.0, -122.0, -156.0)  # 下の層の 3 本の y。1 本目は、+Z から見て 1番管の直線(−77.35)と F 管抜差の中管 1(−98.7)の真ん中
START_ST = 4.0  # 第 4 の枝管の側の直線
EASE_R, EASE_L, EASE_UP = 8.0, 12.0, 12.0  # 右の U 字・左の U 字・上の層への U 字の、曲率が変わる長さ
AUX_LEN = (32.0, 32.0)  # 補助の抜差の中管
UP_ST = 5.0  # 上の層への U 字と F 管抜差の間の直線


def start():
    return (model202702.pine.V4_X + 17.5, -10.0, 34.0)


def _dist(a, b):
    import numpy as np

    return float(np.linalg.norm(np.subtract(a, b)))


def _solve(x_left):
    """x_left: 左の U 字の始まりの x。"""
    import h_route as R
    import numpy as np
    import p_slides as S
    from ubows import LEG, u_bow

    c = model202702.pine.BELL_CENTER[0]
    p = np.array(start())
    v = np.array([0.0, RUN_Y[0] - p[1], Z_LOW - p[2]])
    n = float(np.linalg.norm(v))
    u1 = (180.0, R.u_radius(n, EASE_R), EASE_R, tuple(v))
    pl = RUN_Y[0] - RUN_Y[1]
    u2 = (180.0, R.u_radius(pl, EASE_L), EASE_L, (0, -1, 0))
    apex = x_left - R.reach(u2[:3])
    pa = RUN_Y[1] - RUN_Y[2]
    info = u_bow(pa, with_solid=False)[1]
    x_head = 2 * c - apex - LEG - info["h"]  # 補助の抜差の頭の継ぎ目。頂点が左の U 字と対称
    r1 = R.chain(p, (1, 0, 0), [START_ST, u1, float(p[0] + START_ST - x_left), u2, x_head - AUX_LEN[0] - S.GAP - x_left])
    q = np.array(S.tube_end("f_slide", 2)[0])
    a = np.array([x_head - AUX_LEN[1] - S.GAP, RUN_Y[2], Z_LOW])
    w = np.array([0.0, q[1] - a[1], q[2] - a[2]])
    m = float(np.linalg.norm(w))
    u3 = (180.0, R.u_radius(m, EASE_UP), EASE_UP, tuple(w))
    r2 = R.chain(a, (-1, 0, 0), [float(a[0] - q[0] + UP_ST), u3, UP_ST])
    if _dist(r2["end"], q) > 1e-3:
        raise ValueError(f"F 管 2: 端が合わない({r2['end']}, {q})")
    aux = sum(AUX_LEN) + 2 * S.GAP + info["curve_len"] + 2 * LEG
    return {"tube1": r1, "tube2": r2, "x_head": x_head, "apex": apex, "right": float(p[0] + START_ST + R.reach(u1[:3])), "r": [u1[1], u2[1], u3[1]], "aux": aux,
            "length": r1["length"] + aux + r2["length"]}


def f_slide_length():
    import p_slides as S
    from ubows import LEG, u_bow

    return sum(S.LENGTHS["f_slide"]) + 2 * S.GAP + u_bow(S.PITCHES[2], with_solid=False)[1]["curve_len"] + 2 * LEG


@memo("hop_f_tubes")
def curves():
    """F 管と B♭ 管の全長の差が F_MINUS_BB になる形。"""
    import h_bb_return
    import p_f3_tube
    from scipy.optimize import brentq

    # 枝管の中の差(B♭ − F): 第 3 の左上は B♭ が 45° の枝管 21.642、F がまっすぐ 17.5。第 4 は B♭ が 1 階右下(+ 抜く量)、F が 2 階右下で、第 1 との直結は同じ長さ
    import h_valve4

    ports = 21.642 - 17.5 + h_valve4.OUT_PULL
    want = F_MINUS_BB + h_bb_return.length() + ports - p_f3_tube.wire().length - f_slide_length()
    return _solve(brentq(lambda x: _solve(x)["length"] - want, -110.0, -20.0, xtol=1e-5))


@part("hop_f_tubes")
def parts():
    import h_route as R
    import p_route
    import p_slides as S

    c = curves()
    out = {f"f_tube_{i}": p_route.tube(R.wire(c[f"tube{i}"])) for i in (1, 2)}
    return out | S.fit("f_aux_slide", [(c["x_head"], RUN_Y[1], Z_LOW), (c["x_head"], RUN_Y[2], Z_LOW)], (1.0, 0.0, 0.0), AUX_LEN)
