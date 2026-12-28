"""Pine の第 3 から第 4 への戻りの管(2026-12-27 ユーザー指示)。

- F 管(f_return): F 管抜差の中管 2 → 第 4 の 1 階右上。1 階右上の枝管は +X 向きで斜め上げ。そこから、短い抜差(p_f_loop)の 2 つの L 字の間を通って上がり、
  ベルの内円と同心の円に沿って −Y へ下り、F 管抜差の頭の下をくぐって −X へ進み、U 字(ピッチ PITCH_U)で折り返して中管 2 に入る。
- B♭ 管(bb_return): 第 3 の 2 階左上(−X 向きの枝管)→ U 字 → 第 1〜3 の抜差の上(+Z)を +X へ → L 字 → 第 4 の 1 階左下(斜め上げの枝管)。
平面図は直線と曲げ(p_route)。B♭ 管の U 字は 1 つの平面に入れる(2026-12-28 ユーザー指摘)。寸法はどれも仮。F 管と B♭ 管の全長の差が F_MINUS_BB になるように、F 管の折り返しの x を決める。
"""

from __future__ import annotations

import model202701
import p_route as R
import p_valve4
from shape_cache import memo, part

F_MINUS_BB = 3695.1 - 2754.0  # F 管と B♭ 管の全長の差(ほかのモデルと同じ)
RING, ST_F, R_OUT = 129.2, 3.0, 45.0  # F 管: 沿う円の半径(ベルとの外面どうしの隙間が 1.4 になる値。2026-12-27 ユーザー指示)、枝管の側の直線、円から離れる曲げの半径
PITCH_U, EASE_U, Z_LOW = 60.0, 14.0, 69.5  # F 管: 折り返しの U 字のピッチ(2026-12-27 ユーザー指示「一旦 60 に」)と、曲率が変わる長さ、−X へ進む直線の z(下の 2番管と上の F 管 1 の間)
TAIL_F = 9.0  # F 管: 中管 2 に入る手前のまっすぐな所
BB_Y, BB_Z, BB_LEFT = -56.0, 49.0, -108.811  # B♭ 管: +X へ進む直線の y・z、U 字の頂点の x(F 管 3 の内側)
V3_BB = (-52.5, 10.0, 34.0)  # 第 3 の 2 階左上の枝管の端面(−X 向き)
EASE_BB, BB_L = 14.0, (90.0, 17.0, 10.0)  # B♭ 管: U 字の曲率が変わる長さ、第 4 の手前の L 字


def _span(b):
    """曲げの (進む向き, 横) の移動量。"""
    p = R.bend(*b)[1][-1]
    return float(p[0]), float(abs(p[1]))


def _u(pitch, ease):
    """ピッチ pitch の 180° の曲げの R。"""
    from scipy.optimize import brentq

    return brentq(lambda r: _span((180.0, r, ease))[1] - pitch, ease / 3.0, pitch)


@memo("pine_bb_return")
def bb_return():
    import numpy as np

    q, a = p_valve4.port("F1_225")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    p, bow = V3_BB, (180.0, _u(V3_BB[1] - BB_Y, EASE_BB), EASE_BB)
    s0 = p[0] - BB_LEFT - float(R.bend(*bow)[1][:, 0].max())
    f, w = _span(BB_L)
    line, up = q[0] - f - (p[0] - s0), q[1] - BB_Y - w
    xy, s, th = R.plan(p[:2], 180.0, [s0, bow, line, BB_L, up])
    s_low = s0 + float(R.bend(*bow)[0][-1])
    u = np.linspace(s0, s_low, 61)  # U 字: 高さを y に比例させて、2 本の直線を通る平面に入れる
    k = (np.interp(u, s, xy[:, 1]) - p[1]) / (BB_Y - p[1])
    r = R.spatial(xy, s, th, [(0, p[2]), *zip(u, p[2] + (BB_Z - p[2]) * k), (s_low + line + 5, BB_Z), (s[-1], q[2])], 0.0, -slope)
    return r | {"straights": [float(v) for v in (s0, line, up)], "miss": [float(v) for v in xy[-1] - q[:2]]}


def _f_return(run):
    import numpy as np
    import p_slides

    p, a = p_valve4.port("F1_45")
    slope = float(a[2] / np.hypot(a[0], a[1]))
    q = p_slides.tube_end("f_slide", 2)[0]
    pitch = float((PITCH_U**2 - (q[2] - Z_LOW) ** 2) ** 0.5)  # 平面図でのピッチ。2 本の直線は高さが違うので、芯の間の距離が PITCH_U になるようにする
    h = R.hug(p[:2], 0.0, ST_F, -1, model202701.BELL_CENTER[:2], RING, R_OUT, q[1] + pitch, -180.0)
    u = (180.0, _u(pitch, EASE_U), EASE_U)
    x_u = float(h[0][-1, 0]) - run
    xy, s, th = R.join(h, [run, u, q[0] - x_u])
    down = np.where((xy[:, 0] > 60) & (xy[:, 1] < 0))[0]
    at = lambda y: float(s[down[np.argmin(np.abs(xy[down, 1] - y))]])  # noqa: E731
    s_h, s_t = float(h[1][-1]), float(s[-1] - (q[0] - x_u))
    r = R.spatial(xy, s, th, [(0, p[2]), (at(-30.0), 56.0), (at(-75.0), 62.0), (s_h, Z_LOW), (s_h + run, Z_LOW), (s_t, q[2]), (s[-1], q[2])], slope, 0.0)
    return r | {"solution": [float(v) for v in h[3]], "run": run, "tail": q[0] - x_u, "x_u": x_u, "apex": float(xy[:, 0].min()), "miss": [float(v) for v in xy[-1] - q[:2]]}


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
# B♭: V4 2 階左上 21.642、V1 2 階右上 21.642、V3 2 階左上 21.642、V4 1 階左下 23.056  F: V4 2 階右下 21.642、V1 1 階右上 17.5、V3 1 階左上 17.5、V4 1 階右上 21.642 + 抜く量
PORTS = 2 * (21.642 - 17.5) + 23.056 - (21.642 + p_valve4.F_IN[1])


@part("pine_returns")
def parts():
    return {"bb_return_tube": R.tube(R.wire(bb_return())), "f_return_tube": R.tube(R.wire(f_return(), TAIL_F))}


if __name__ == "__main__":
    import p_returns as P

    for n, r in (("B♭", P.bb_return()), ("F", P.f_return())):
        print(n, {k: v for k, v in r.items() if k != "points"}, "最小 R", R.rmin(R.wire(r)))
