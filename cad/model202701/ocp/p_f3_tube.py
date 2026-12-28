"""Pine の F 管 3: 第 3 の 1 階左上の枝管から、ベルの内円に沿って下り、F 管抜差の中管 1 まで(2026-12-27 ユーザー指示)。

枝管の向き(斜め 45°)へ出て、半径 34 ほどの曲げで左へ回り、ベルの内円と同心の円(半径 RING)に沿って −Y へ進み、+X を向いて中管 1 に入る。
- 平面図の曲率は「きつい → 内円に沿う(緩い)→ きつい」の 1 回だけ変え、間を長く(EASE)なだらかにつなぐ。途中に直線に近い所を作らない(2026-12-27 ユーザー「波打ってる気がする」。
  その前は初めの曲げを R 40 にして内円の外へ出し、直線に近い所をはさんで内円へ戻していた)。
- Z は、枝管を出てすぐ上げ始め、中管 1 の手前まで、傾きを少しずつ緩めながら上げる。
"""

from __future__ import annotations

import math

import model202701
import p_route as R
import p_slides
from shape_cache import memo, part

D45 = math.sqrt(0.5)
PORT = (-35.0 - 17.5 * D45, 17.5 * D45, 17.0)  # 第 3 の 1 階左上の枝管の端面(向きは 135°)
RING = 129.37  # 沿う円の半径。ベルとの外面どうしの隙間が、一番近い y −21 で 1.4 になる値(2026-12-27・29 ユーザー指示。129.27 では 1.50 だった)
S0, R_OUT = 6.072, 50.0  # 枝管の側の直線(一番上の y がこれで決まる。第 1 の側の p_f_loop の頂点 29.39 に合わせる。長いほど初めの曲げがきつい: 9.17 で R 28、6.07 で R 32.7、0 でも 41 が上限。2026-12-29)、内円から離れる曲げの半径(2026-12-29 ユーザー指示「角ばって見える。早めにベルから離れてよい」。前は 34)
EASE = (9.0, 50.0, 28.0, 18.0)  # 曲率が変わる長さ: 直線 → 初めの曲げ → 内円 → 終わりの曲げ → 直線
EASE_Z = 24.0  # Z の傾きが変わる長さ(両端)
FRONT = 0.55  # Z を前半で多く上げる割合(0 で一定の傾き)。B♭ 管の戻りの U 字と 1番管をよける


def _plan(y_end):
    """平面図: 直線 S0 → 初めの曲げ → RING → R_OUT → y = y_end で +X 向き。点・道のり・向き(rad)と解(初めの曲げの半径と、曲率が一定の所の 3 つの長さ)。"""
    import numpy as np
    from scipy.optimize import least_squares

    c = np.array(model202701.BELL_CENTER[:2])

    def shape(x):
        w = np.array([S0, EASE[0], x[1], EASE[1], x[2], EASE[2], x[3], EASE[3]])
        v = np.array([0, 0, 1 / x[0], 1 / x[0], 1 / RING, 1 / RING, 1 / R_OUT, 1 / R_OUT, 0])
        at = np.r_[0, np.cumsum(w)]
        s = np.linspace(0, at[-1], 1201)
        i = np.clip(np.searchsorted(at[1:], s), 0, len(w) - 1)
        u = np.clip((s - at[i]) / np.maximum(w[i], 1e-9), 0, 1)
        k = v[i] + (v[i + 1] - v[i]) * u * u * (3 - 2 * u)
        th = math.radians(135) + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * s[1]
        d = np.c_[np.cos(th), np.sin(th)]
        return np.array(PORT[:2]) + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0) * s[1]], s, th, (at[4] + at[5]) / 2

    def miss(x):
        xy, s, th, m = shape(x)
        p, t = [np.interp(m, s, xy[:, i]) for i in (0, 1)], np.interp(m, s, th)
        return np.r_[p + RING * np.array([-np.sin(t), np.cos(t)]) - c, (th[-1] - 2 * np.pi) * 100, xy[-1, 1] - y_end] / 10

    sol = least_squares(miss, [33, 35, 45, 25], bounds=([20, 0, 0, 0], [60, 150, 200, 100]))
    if sol.cost > 1e-8:
        raise ValueError(f"F 管 3: 条件を満たす形がない(残り {sol.cost:.2g})")
    return *shape(sol.x)[:3], sol.x


@memo("pine_f3_curve")
def curve():
    import numpy as np

    x1, y1, z1 = p_slides.tube_end("f_slide", 1)[0]
    h = _plan(y1)
    st = x1 - float(h[0][-1, 0])
    xy, s, th = R.join(h, [st])
    up = float(h[1][-1]) + 10.0  # ここまでに中管 1 の高さへ上げる
    v = np.linspace(0, up, 2001)
    w = np.clip(np.minimum(v, up - v) / EASE_Z, 0, 1) * (1 - FRONT * (2 * v / up - 1))
    f = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2)]
    u = np.linspace(0, s[-1], int(s[-1] / 5) + 1)
    z = PORT[2] + (z1 - PORT[2]) * np.interp(u, v, f / f[-1])
    pts = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1]), z]
    return {"points": [tuple(float(c) for c in q) for q in pts], "t0": (-D45, D45, 0.0), "t1": (1.0, 0.0, 0.0), "solution": [float(c) for c in h[3]], "straight": st,
            "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()), "slope_deg": float(np.degrees(np.arctan(np.gradient(z, u).max()))),
            "xmin": float(xy[:, 0].min()), "top": float(xy[:, 1].max())}


def wire():
    """芯線。第 3 の枝管 → F 管抜差。"""
    return R.wire(curve(), 20.0)


@part("pine_f3_tube")
def parts():
    return {"f3_tube": R.tube(wire())}


if __name__ == "__main__":
    import p_f3_tube as F

    print({k: v for k, v in F.curve().items() if k != "points"}, "最小 R", R.rmin(F.wire()))
