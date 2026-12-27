"""Pine の F 管のループの、第 4 から第 1 まで(2026-12-27 ユーザー指示)。

第 4 の 2 階右下の枝管から +X に出る → L 字で −Y へ → U 字の抜差(頭は −Y)→ 右の脚を +Y へ戻る → 左へ 135° 回りながら Z を 34 から 17 へ下げる
→ 第 1 の 1 階右上の、斜め 45° を向く枝管へ入る。
- 左の脚の x は L 字の曲げ半径 R_L で決まり、右の脚はそこから PITCH。
- 135° の曲げは、平面図で 1 つの円弧(両端だけ曲率を EASE でなだらかにする)。半径と、第 1 の手前の斜めの直線は、第 1 の枝管の端面に合わせて解く。
- Z は、第 1 の枝管を出てすぐ、ほぼ一定の傾きで上げる(2026-12-27 ユーザー指示。前は初めの 7 割で下げきっていて、第 1 の側が長く同じ高さだった)。
"""

from __future__ import annotations

import math

import model202701  # noqa: F401  (import のパスを足す)
from shape_cache import memo, part

BORE, WALL = 12.0, 0.4
Z_V4, Z_V1 = 34.0, 17.0
START = (87.5, -10.0)  # 第 4 の 2 階右下の枝管の端面(+X 向き)
R_L, ST_L = 15.0, 2.0  # L 字の曲げ半径、枝管の側の直線
PITCH = 32.0  # U 字のピッチ(2026-12-27 ユーザー指示。前は 24.5)
X_A = START[0] + ST_L + R_L  # 抜差の左右の脚の x
X_B = X_A + PITCH
Y_HEAD = -57.0  # 中管と頭の継ぎ目の y(奥まで差し込んだ位置)
LEN_A, LEN_B = 26.0, 33.0  # 左右の中管の長さ。外管に入る長さはこれより 6 短い(桂の分)ので 20・27。最低 20 入れる(2026-12-27 ユーザー指示)。右を長くする。前は 55・42 → 20・35(長すぎ)→ 12・22(短すぎ)
GAP = 1.0  # 中管の開いた端と管の端の間(p_slides.GAP と同じ)
Y_A, Y_B = Y_HEAD + LEN_A + GAP, Y_HEAD + LEN_B + GAP  # 左右の脚の、つながる管の端の y(そこから −Y が抜差)
ST_B = 5.0  # 135° の曲げの手前の直線
EASE, EASE_Z = 14.0, 20.0  # 135° の曲げの両端で曲率が変わる長さ、Z の傾きが変わる長さ
D45 = math.sqrt(0.5)
V1_PORT = (35.0 + 17.5 * D45, 17.5 * D45)  # 第 1 の 1 階右上の枝管の端面(外向きは (1, 1))


@memo("pine_f_loop_curve")
def curve():
    """右の脚の直線の終わりから第 1 の枝管の端面まで: 点と、曲げの半径・斜めの直線・平面図の一番上の y・Z の一番急な傾き。"""
    import numpy as np
    import p_route as R
    from scipy.optimize import brentq

    a = (X_B, Y_B + ST_B)

    def end(r):  # 曲げの終わりから枝管の端面まで: (斜めの直線の長さ、横のずれ)
        d = np.array(V1_PORT) - R.plan(a, 90.0, [(135.0, r, EASE)])[0][-1]
        return float(-D45 * (d[0] + d[1])), float(D45 * (d[0] - d[1]))

    r = brentq(lambda v: end(v)[1], 20.0, 70.0)
    if (d := end(r)[0]) < 3.0:
        raise ValueError(f"F 管のループ: 第 1 の手前の直線が短い({d:.2f})")
    xy, s, _ = R.plan(a, 90.0, [(135.0, r, EASE), d])
    u = np.linspace(0, s[-1], 45)
    slope = 1 / (s[-1] - EASE_Z)  # 両端の EASE_Z で傾きが 0 から一定の値へなだらかに変わる
    v = np.linspace(0, s[-1], 2001)
    w = np.clip(np.minimum(v, s[-1] - v) / EASE_Z, 0, 1)
    f = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2)]
    z = Z_V4 + (Z_V1 - Z_V4) * np.interp(u, v, f / f[-1])
    pts = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1]), z]
    return {"points": [tuple(float(c) for c in q) for q in pts], "r": r, "straight": d, "top_y": float(xy[:, 1].max()), "slope_deg": math.degrees(math.atan((Z_V4 - Z_V1) * slope))}


def wires():
    """芯線。{部品名: Wire}(管だけ。抜差は slide)"""
    from build123d import Edge, Line, RadiusArc, Vector, Wire

    x, y = START
    a, b = Vector(x + ST_L, y, Z_V4), Vector(X_A, y - R_L, Z_V4)
    pts = [Vector(*p) for p in curve()["points"]]
    t0, t1 = Vector(0, 1, 0), Vector(-D45, -D45, 0)
    return {"f_loop_tube_v4": Wire([Line((x, y, Z_V4), a), RadiusArc(a, b, R_L), Line(b, (X_A, Y_A, Z_V4))]),
            "f_loop_tube_v1": Wire([Line((X_B, Y_B, Z_V4), pts[0]), Edge.make_spline(pts, tangents=[t0, t1], scale=False)])}


def slide():
    """{名前: 形}: 抜差の中管・桂・外管・頭。"""
    import p_slides

    return p_slides.fit("f_loop", [(X_A, Y_HEAD, Z_V4), (X_B, Y_HEAD, Z_V4)], (0.0, -1.0, 0.0), (LEN_A, LEN_B))


@part("pine_f_loop")
def parts():
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    out = {}
    for n, w in wires().items():
        s = np.linspace(0, w.length, 101)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    return out | slide()


def length():
    """第 4 の枝管の端面から第 1 の枝管の端面までの芯線の長さ(抜差は奥まで差し込んだ姿)。"""
    from ubows import LEG, u_bow

    return sum(w.length for w in wires().values()) + (Y_A - Y_HEAD) + (Y_B - Y_HEAD) + u_bow(X_B - X_A, with_solid=False)[1]["curve_len"] + 2 * LEG


if __name__ == "__main__":
    import p_f_loop as F

    print({k: v for k, v in F.curve().items() if k != "points"}, "長さ", F.length())
