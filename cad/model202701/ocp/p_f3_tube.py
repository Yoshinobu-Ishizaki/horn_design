"""Pine の F 管 3: 第 3 の 1 階左上の枝管から、ベルの内円に沿って下り、F 管抜差の中管 1 まで(2026-12-27 ユーザー指示)。

枝管の向き(斜め 45°)へ出て、半径 R1 の 1 つの円弧で左へ回り、ベルの内円と同心の円(半径 RING)に沿って −Y へ進み、+X を向いて中管 1 に入る。
円弧と RING の間は、緩い曲げでつなぐ(初めの曲げを大きくするため、そこは内円より少し外へ出る。Z が低く、ベルの管の下を通る)。どこも反時計回り。
Z は、枝管を出てすぐ上げ始める(2026-12-27 ユーザー指示。第 1 の側の p_f_loop と同様に)。
"""

from __future__ import annotations

import math

import model202701
import p_route as R
import p_slides
from shape_cache import memo, part

D45 = math.sqrt(0.5)
PORT = (-35.0 - 17.5 * D45, 17.5 * D45, 17.0)  # 第 3 の 1 階左上の枝管の端面(向きは 135°)
RING = 129.27  # 沿う円の半径。ベルとの外面どうしの隙間が 1.4 になる値(2026-12-27 ユーザー指示)
S0, R1, L1, R_OUT, EASE = 2.0, 40.0, 78.0, 34.0, 14.0  # 枝管の側の直線、初めの曲げの半径と(一定の所の)長さ、内円から離れる曲げの半径、曲率が変わる長さ
Z_MID = 35.0  # y = −15 での z。ここまでほぼ一定の傾きで上げる


def _plan(y_end):
    """平面図: 直線 S0 → R1 で L1 → 緩い曲げ → RING → R_OUT → y = y_end で +X 向き。点・道のり・向き(rad)と解(緩い曲げの曲率、3 つの長さ)。"""
    import numpy as np
    from scipy.optimize import least_squares

    c = np.array(model202701.BELL_CENTER[:2])

    def shape(x):
        km, l2, lc, l3 = x[0] / 100, *x[1:]
        at = np.cumsum([S0, EASE, L1, EASE, l2, EASE, lc, EASE, l3, EASE])
        s = np.linspace(0, at[-1], 1201)
        k = np.interp(s, np.r_[0, at], [0, 0, 1 / R1, 1 / R1, km, km, 1 / RING, 1 / RING, 1 / R_OUT, 1 / R_OUT, 0])
        th = math.radians(135) + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * s[1]
        d = np.c_[np.cos(th), np.sin(th)]
        return np.array(PORT[:2]) + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0) * s[1]], s, th, (at[5] + at[6]) / 2

    def miss(x):
        xy, s, th, m = shape(x)
        p, t = [np.interp(m, s, xy[:, i]) for i in (0, 1)], np.interp(m, s, th)
        return np.r_[p + RING * np.array([-np.sin(t), np.cos(t)]) - c, (th[-1] - 2 * np.pi) * 100, xy[-1, 1] - y_end] / 10

    sol = least_squares(miss, [0.1, 25, 10, 35], bounds=([0, 0, 0, 0], [3, 200, 300, 200]))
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
    top = int(np.argmax(xy[:, 1]))
    down = np.where((np.arange(len(s)) > top) & (xy[:, 0] < -60))[0]  # 一番上を過ぎた左の側だけで、y の位置を引く
    at = lambda y: float(s[down[np.argmin(np.abs(xy[down, 1] - y))]])  # noqa: E731
    r = R.spatial(xy, s, th, [(0, PORT[2]), (15.0, 18.6), (at(-15.0), Z_MID), (at(-50.0), 54.0), (at(-85.0), 74.0), (s[-1] - st + 10, z1), (s[-1], z1)], 0.0, 0.0)
    return r | {"solution": [float(v) for v in h[3]], "straight": st, "xmin": float(xy[:, 0].min()), "top": float(xy[:, 1].max()), "out": float(np.hypot(*(xy - model202701.BELL_CENTER[:2]).T).max())}


def wire():
    """芯線。第 3 の枝管 → F 管抜差。"""
    return R.wire(curve(), 20.0)


@part("pine_f3_tube")
def parts():
    return {"f3_tube": R.tube(wire())}


if __name__ == "__main__":
    import p_f3_tube as F

    print({k: v for k, v in F.curve().items() if k != "points"}, "最小 R", R.rmin(F.wire()))
