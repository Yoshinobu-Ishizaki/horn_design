"""Pine の第 3 から第 4 への戻りの管(2026-12-27 ユーザー指示)。

- F 管(f_return): F 管抜差の中管 2 → 第 4 の 1 階右上。1 階右上の枝管は +X 向きで斜め上げ。そこから、短い抜差(p_f_loop)の 2 つの L 字の間を通って上がり、
  ベルの内円と同心の円に沿って −Y へ下り、F 管抜差の頭の下をくぐって −X へ進み、U 字(ピッチは 32 以上)で折り返して中管 2 に入る。
- B♭ 管(bb_return): 第 3 の 2 階左上(斜め 45°)→ F 管 3 の内側を並んで大きく回る → 第 1〜3 の抜差の上(+Z)を +X へ → L 字 → 第 4 の 1 階左下(斜め上げの枝管)。
平面図は直線と曲げ(p_route)。寸法はどれも仮。F 管と B♭ 管の全長の差が F_MINUS_BB になるように、F 管の折り返しの x を決める。隙間は計算していない。
"""

from __future__ import annotations

import model202701
import p_route as R
from shape_cache import memo, part

F_MINUS_BB = 3695.1 - 2754.0  # F 管と B♭ 管の全長の差(ほかのモデルと同じ)
RING, ST_F, R_OUT = 124.0, 3.0, 45.0  # F 管: 沿う円の半径、枝管の側の直線、円から離れる曲げの半径
PITCH_U, EASE_U = 34.0, 10.0  # F 管: 折り返しの U 字のピッチ(ユーザーの希望は 32 以上)と、曲率が変わる長さ
BB_Y, BB_Z, BB_LEFT = -50.0, 49.5, -104.0  # B♭ 管: +X へ進む直線の y・z、左端の x(F 管 3 の内側に 16 離して並べる)
BB_TOP, BB_LOW, BB_L = (135.0, 27.0, 12.0), (90.0, 33.0, 16.0), (90.0, 21.0, 14.0)  # B♭ 管の曲げ: 上、左下、第 4 の手前の L 字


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

    q, a = p_valve4.port("F1_225")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    p = p_valve4.V3_BB
    s0 = float(R.plan(p[:2], 135.0, [0.0, BB_TOP])[0][-1, 0] - BB_LEFT) * 2**0.5
    top = R.plan(p[:2], 135.0, [s0, BB_TOP])[0][-1]
    (f1, w1), (f2, w2) = _span(BB_LOW), _span(BB_L)
    down = float(top[1]) - f1 - BB_Y
    line, up = q[0] - f2 - (float(top[0]) + w1), q[1] - BB_Y - w2
    xy, s, th = R.plan(p[:2], 135.0, [s0, BB_TOP, down, BB_LOW, line, BB_L, up])
    s_top = s0 + R.bend(*BB_TOP)[0][-1]
    s_low = s_top + down + R.bend(*BB_LOW)[0][-1]
    r = R.spatial(xy, s, th, [(0, p[2]), (s_top, p[2] + 1.0), (s_low - 14, BB_Z), (s_low + line, BB_Z), (s[-1], q[2])], 0.0, -slope)
    return r | {"straights": [float(v) for v in (s0, down, line, up)], "top": float(xy[:, 1].max()), "miss": [float(v) for v in xy[-1] - q[:2]]}


def _f_return(run):
    import numpy as np
    import p_slides
    import p_valve4

    p, a = p_valve4.port("F1_45")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    q = p_slides.tube_end("f_slide", 2)[0]
    h = R.hug(p[:2], 0.0, ST_F, -1, model202701.BELL_CENTER[:2], RING, R_OUT, q[1] + PITCH_U, -180.0)
    u = (180.0, _u(PITCH_U), EASE_U)
    x_u = float(h[0][-1, 0]) - run
    xy, s, th = R.join(h, [run, u, q[0] - x_u])
    down = np.where((xy[:, 0] > 60) & (xy[:, 1] < 0))[0]
    at = lambda y: float(s[down[np.argmin(np.abs(xy[down, 1] - y))]])  # noqa: E731
    s_h, s_t = float(h[1][-1]), float(s[-1] - (q[0] - x_u))
    r = R.spatial(xy, s, th, [(0, p[2]), (at(-30.0), 56.0), (at(-85.0), 62.0), (s_h, 66.0), (s_h + run, 74.0), (s_t, q[2]), (s[-1], q[2])], slope, 0.0)
    return r | {"solution": [float(v) for v in h[3]], "run": run, "x_u": x_u, "apex": float(xy[:, 0].min()), "miss": [float(v) for v in xy[-1] - q[:2]]}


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
    return _f_return(brentq(lambda v: _f_return(v)["length"] - want, 100.0, 220.0, xtol=1e-4))


# 枝管とローターの中の長さの差(B♭ − F)。中心から端面まで: 45° の枝管 21.642、斜め上げの枝管 23.056、まっすぐな管 17.5
# B♭: V4 2 階左上 21.642、V1 2 階右上 21.642、V3 2 階左上 17.5、V4 1 階左下 23.056  F: V4 2 階右下 21.642、V1 1 階右上 17.5、V3 1 階左上 17.5、V4 1 階右上 23.056
PORTS = 21.642 - 17.5


@part("pine_returns")
def parts():
    return {"bb_return_tube": R.tube(R.wire(bb_return())), "f_return_tube": R.tube(R.wire(f_return()))}


if __name__ == "__main__":
    import p_returns as P

    for n, r in (("B♭", P.bb_return()), ("F", P.f_return())):
        print(n, {k: v for k, v in r.items() if k != "points"}, "最小 R", R.rmin(R.wire(r)))
