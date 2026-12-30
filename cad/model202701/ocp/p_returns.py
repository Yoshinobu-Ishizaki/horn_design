"""Pine の第 3 から第 4 への戻りの管(2026-12-27 ユーザー指示)。

- F 管(f_return): F 管抜差の中管 2 → 第 4 の 1 階右上。1 階右上の枝管は +X 向きで斜め上げ。そこから、短い抜差(p_f_loop)の 2 つの L 字の間を通って上がり、
  ベルの内円と同心の円に沿って −Y へ下り、F 管抜差の頭の下をくぐって −X へ進み、U 字(ピッチ PITCH_U)で折り返して中管 2 に入る。
- B♭ 管(bb_return): 第 3 の 2 階左上(−X 向きの枝管)→ U 字 → 第 1〜3 の抜差の上(+Z)を +X へ → L 字 → 第 4 の 1 階左下(斜め上げの枝管)。
平面図は直線と曲げ(p_route)。B♭ 管の U 字と L 字は、それぞれ 1 つの平面の中の曲げにする(2026-12-28・29 ユーザー指示)。寸法はどれも仮。F 管と B♭ 管の全長の差が F_MINUS_BB になるように、F 管の折り返しの x を決める。
"""

from __future__ import annotations

import model202701
import p_route as R
import p_valve4
from shape_cache import memo, part

F_MINUS_BB = 3695.1 - 2754.0  # F 管と B♭ 管の全長の差(ほかのモデルと同じ)
RING, ST_F, R_OUT = 129.26, 3.0, 45.0  # F 管: 沿う円の半径(ベルとの外面どうしの隙間が、一番近い y −63 で 1.4 になる値。2026-12-27 ユーザー指示。129.2 では 1.46 だった)、枝管の側の直線、円から離れる曲げの半径
PITCH_U, EASE_U, Z_LOW = 60.0, 13.6, 69.5  # F 管: 折り返しの U 字のピッチ(2026-12-27 ユーザー指示「一旦 60 に」)と、曲率が変わる長さ、−X へ進む直線の z(下の 2番管と上の F 管 1 の間)
TAIL_F = 5.0  # F 管: 中管 2 に入る手前のまっすぐな所
BB_Y, BB_Z, BB_LEFT = -56.0, 49.0, -101.13  # B♭ 管: +X へ進む直線の y・z、U 字の頂点の x。F 管の戻りの U 字の両端に直線が 5 残る所まで +X へ寄せた(2026-12-29 ユーザー指示。前は −108.811)。F 管のほかの所を変えたら合わせ直す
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
    """B♭ 管の戻り。直線・U 字・直線・L 字・直線で、U 字と L 字はそれぞれ 1 つの平面の中の曲げ。U 字の両脚は、第 3 の枝管の端面の x から同じ長さ。
    segments: 区間ごとの点(直線は両端だけ)、points: 全体を約 5 おきに並べた点。"""
    import numpy as np

    ex, p, (q, a) = np.array([1.0, 0.0, 0.0]), np.array(V3_BB), p_valve4.port("F1_225")
    v = np.array([0.0, BB_Y - p[1], BB_Z - p[2]])  # U 字の平面の中で、2 本の直線に直角
    pitch = float(np.linalg.norm(v))
    v /= pitch
    leg = float((BB_Y - q[1]) / a[1])
    c = q + leg * a  # 直線と枝管の軸の交点
    if abs(c[2] - BB_Z) > 1e-6 or abs(a[0]) > 1e-9:
        raise ValueError(f"B♭ 管の戻り: 枝管の軸が直線と交わらない({c})")
    u = R.bend(180.0, _u(pitch, EASE_BB), EASE_BB)
    b = R.bend(*BB_L)
    f, w = _span(BB_L)
    s0 = p[0] - BB_LEFT - float(u[1][:, 0].max())
    u3 = p - s0 * ex - u[1][:, :1] * ex + np.abs(u[1][:, 1:]) * v
    l3 = c - f * ex + b[1][:, :1] * ex - np.abs(b[1][:, 1:]) * a
    line, up = float(l3[0, 0] - u3[-1, 0]), leg - w
    if min(s0, line, up) < 0:
        raise ValueError(f"B♭ 管の戻り: 直線の長さが負({s0:.2f}, {line:.2f}, {up:.2f})")
    segs = [np.array([p, u3[0]]), u3[::20], np.array([u3[-1], l3[0]]), l3[::20], np.array([l3[-1], q])]
    pts = []
    for k, g in enumerate(segs):
        if k % 2 == 0:
            g = np.linspace(g[0], g[1], max(2, int(np.linalg.norm(g[1] - g[0]) / 5) + 1))
        pts += [tuple(map(float, x)) for x in g[1 if k else 0:]]
    return {"points": pts, "segments": [[tuple(map(float, x)) for x in g] for g in segs], "t0": (-1.0, 0.0, 0.0), "t1": tuple(float(-x) for x in a),
            "length": s0 + float(u[0][-1]) + line + float(b[0][-1]) + up, "straights": [s0, line, up]}


def bb_wire():
    """B♭ 管の戻りの芯線。"""
    from build123d import Edge, Line, Vector, Wire

    r = bb_return()
    g = [[Vector(*p) for p in s] for s in r["segments"]]
    x = Vector(1, 0, 0)
    return Wire([Line(*g[0]), Edge.make_spline(g[1], tangents=[-x, x], scale=False), Line(*g[2]), Edge.make_spline(g[3], tangents=[x, Vector(*r["t1"])], scale=False), Line(*g[4])])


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
    v = np.linspace(s_h + run, s_t, 61)  # U 字: 高さを y に比例させて、2 本の直線を通る平面に入れる(ピッチの中央で対称。2026-12-29 ユーザー指示)
    k = (np.interp(v, s, xy[:, 1]) - q[1] - pitch) / -pitch
    r = R.spatial(xy, s, th, [(0, p[2]), (at(-30.0), 56.0), (at(-75.0), 62.0), (s_h, Z_LOW), *zip(v, Z_LOW + (q[2] - Z_LOW) * k), (s[-1], q[2])], slope, 0.0)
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
    return _f_return(brentq(lambda v: _f_return(v)["length"] - want, 110.0, 220.0, xtol=1e-4))  # 下限は U 字の直線が 0 になる長さ(約 108.7)より長く


# 枝管とローターの中の長さの差(B♭ − F)。中心から端面まで: 45° の枝管 21.642、斜め上げの枝管 21.642 + 抜く量、まっすぐな管 17.5
# B♭: V4 2 階左上 21.642 + V4_DX、V1 2 階右上 21.642、V3 2 階左上 21.642、V4 1 階左下 21.642 + 抜く量  F: V4 2 階右下 21.642、V1 1 階右上 17.5、V3 1 階左上 17.5、V4 1 階右上 21.642 + 抜く量
PORTS = 2 * (21.642 - 17.5) + p_valve4.PULL - p_valve4.F_IN[1] + model202701.V4_DX


@part("pine_returns")
def parts():
    return {"bb_return_tube": R.tube(bb_wire()), "f_return_tube": R.tube(R.wire(f_return(), TAIL_F))}


if __name__ == "__main__":
    import p_returns as P

    for n, r, w in (("B♭", P.bb_return(), P.bb_wire()), ("F", P.f_return(), R.wire(P.f_return()))):
        print(n, {k: v for k, v in r.items() if k not in ("points", "segments")}, "最小 R", R.rmin(w))
