"""Pine の第 3 から第 4 への戻りの管(2026-12-27 ユーザー指示)。

- F 管(f_return): F 管抜差の中管 2 → 第 4 の 1 階右上。1 階右上の枝管は +X 向きで斜め上げ。そこから、短い抜差(p_f_loop)の 2 つの L 字の間を通って上がり、
  −Y へ回って短い抜差の上(+Z)・主管抜差の下を通り、F 管抜差の頭の下をくぐって −X へ進み、U 字で折り返して中管 2 に入る。
- B♭ 管(bb_return): 第 3 の 2 階左上(−X 向き)→ 大きな U 字 → 第 1〜3 の抜差の上(+Z)を +X へ → L 字 → 第 4 の 1 階左下(斜め上げの枝管)。
芯線は p_route で作る(どちらも、ここでは第 4 の側から第 3 の側へ描く)。寸法はどれも仮。F 管と B♭ 管の全長の差が F_MINUS_BB になるように、F 管の折り返しの x を決める。
"""

from __future__ import annotations

import model202701  # noqa: F401  (import のパスを足す)
import p_route as R
from shape_cache import memo, part

F_MINUS_BB = 3695.1 - 2754.0  # F 管と B♭ 管の全長の差(ほかのモデルと同じ)
X_F, Y_F = 118.5, -113.0  # F 管: 短い抜差の 2 本の脚の間を −Y へ進む x、−X へ進む y
BEND_F1, BEND_F2, EASE_U = (-90.0, 21.0, 12.0), (-90.0, 34.0, 20.0), 10.0
BB_Y, BB_Z = -66.0, 49.5  # B♭ 管: +X へ進む直線の y・z
V3_BB = (-52.5, 10.0, 34.0)  # 第 3 の 2 階左上の枝管の端面(−X 向き)
ST = 3.0  # 端の直線


def _span(b):
    """曲げの (進む向き, 横) の移動量。"""
    p = R.bend(*b)[1][-1]
    return float(p[0]), float(abs(p[1]))


def _u(pitch):
    """ピッチ pitch の 180° の曲げの R。"""
    from scipy.optimize import brentq

    return brentq(lambda r: _span((180.0, r, EASE_U))[1] - pitch, EASE_U / 3.0, pitch)


@memo("pine_bb_return")
def bb_return():
    import numpy as np
    import p_valve4

    p, a = p_valve4.port("F1_225")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    b1 = (-90.0, 26.0, 20.0)
    f, w = _span(b1)
    pitch = V3_BB[1] - BB_Y
    u = (-180.0, _u(pitch), EASE_U)
    down = p[1] - BB_Y - f  # −Y への直線
    x0 = p[0] - w
    back = x0 - (V3_BB[0] - ST)
    xy, s, th = R.plan(p[:2], -90.0, [down, b1, back, u, ST])
    s_line, s_u = down + R.bend(*b1)[0][-1], s[-1] - ST - R.bend(*u)[0][-1]
    r = R.spatial(xy, s, th, [(0, p[2]), (s_line, BB_Z), (s_u + 25, BB_Z), (s[-1] - ST, V3_BB[2]), (s[-1], V3_BB[2])], slope, 0.0)
    return r | {"miss": [float(v) for v in xy[-1] - V3_BB[:2]]}


def _f_return(run):
    import numpy as np
    import p_slides
    import p_valve4

    p, a = p_valve4.port("F1_45")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    q = p_slides.tube_end("f_slide", 2)[0]
    (f1, w1), (f2, w2) = _span(BEND_F1), _span(BEND_F2)
    pitch = Y_F - q[1]
    u = (180.0, _u(pitch), EASE_U)
    items = [X_F - p[0] - f1, BEND_F1, p[1] - w1 - Y_F - f2, BEND_F2, run, u]
    x_u = X_F - w2 - run
    items.append(q[0] - x_u)
    xy, s, th = R.plan(p[:2], 0.0, items)
    at = lambda x, y: float(s[np.argmin(np.hypot(*(xy - [x, y]).T))])  # noqa: E731
    s_u = s[-1] - items[-1] - R.bend(*u)[0][-1]
    r = R.spatial(xy, s, th, [(0, p[2]), (at(X_F, -28.0), 53.0), (at(X_F, -60.0), 61.0), (at(80.0, Y_F), 65.0), (at(50.0, Y_F), 68.0), (s_u + 20, 80.0),
                              (s[-1] - items[-1], q[2]), (s[-1], q[2])], slope, 0.0)
    return r | {"straights": [float(v) for v in items if not isinstance(v, tuple)], "miss": [float(v) for v in xy[-1] - q[:2]]}


@memo("pine_f_return")
def f_return():
    """F 管と B♭ 管の全長の差が F_MINUS_BB になる形。"""
    import p_f3_tube
    import p_f_loop
    import p_slides
    from scipy.optimize import brentq
    from ubows import LEG, u_bow

    n = p_slides
    slide = sum(n.LENGTHS["f_slide"]) + 2 * n.GAP + u_bow(n.PITCHES[2], with_solid=False)[1]["curve_len"] + 2 * LEG
    want = F_MINUS_BB + bb_return()["length"] + PORTS - p_f_loop.length() - p_f3_tube.wire().length - slide
    return _f_return(brentq(lambda v: _f_return(v)["length"] - want, 86.0, 180.0, xtol=1e-4))


# 枝管とローターの中の長さの差(B♭ − F)。中心から端面まで: 45° の枝管 21.642、52° の斜めの枝管 23.056、まっすぐな管 17.5
# B♭: V4 2 階左上 21.642、V1 2 階右上 21.642、V3 2 階左上 21.642、V4 1 階左下 23.056  F: V4 2 階右下 21.642、V1 1 階右上 17.5、V3 1 階左上 17.5、V4 1 階右上 23.056
PORTS = 2 * (21.642 - 17.5)


@part("pine_returns")
def parts():
    return {"bb_return_tube": R.tube(R.wire(bb_return())), "f_return_tube": R.tube(R.wire(f_return()))}


if __name__ == "__main__":
    import p_returns as P

    for n, r in (("B♭", P.bb_return()), ("F", P.f_return())):
        print(n, {k: v for k, v in r.items() if k != "points"}, "最小 R", R.rmin(R.wire(r)))
