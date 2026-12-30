"""Pine の F 管のループの、第 4 から第 1 まで(2026-12-27 ユーザー指示)。

第 4 の 2 階右下の枝管から +X に出る → L 字で −Y へ → U 字の抜差(頭は −Y)→ 右の脚を +Y へ戻る → 左へ 135° 回りながら Z を 34 から 17 へ下げる
→ 第 1 の 1 階右上の、斜め 45° を向く枝管へ入る。
- 左の脚の x は L 字の曲げ半径 R_L で決まり、右の脚はそこから PITCH。
- 135° の曲げは、平面図で 1 つの円弧に近い形(第 1 の側 R1 から抜差の側 R2 へ少しずつ緩くなる)。R1・R2 と長さは、両端の位置と向きに合わせて解く。
  頂点の y は第 3 の側の F 管 3(p_f3_tube)とそろえる(2026-12-27 ユーザー指示)。前は R 46.5 で 7 高かった。抜差を 5 下げて曲げの場所を作った。
- Z は、第 1 の手前の FLAT を除いて、曲げが 1 つの平面に収まる高さにする(2026-12-29 ユーザー指示)。平面は抜差の右の脚の軸を含み、第 1 の側へ下がる。
  両端が水平なので全体は平面にできず、第 1 の手前だけで水平に戻す。前は道のりに対してほぼ一定の傾きで、平面から最大 0.70 ずれていた。
"""

from __future__ import annotations

import math

import model202701
from shape_cache import memo, part

BORE, WALL = 12.0, 0.4
Z_V4, Z_V1 = 34.0, 17.0
START = (model202701.V4_X + 17.5, -10.0)  # 第 4 の 2 階右下の枝管の端面(+X 向き)
R_L, ST_L = 15.0, 2.0 - model202701.V4_DX  # L 字の曲げ半径、枝管の側の直線(第 4 をずらしても抜差の x が動かない長さ)
PITCH = 32.0  # U 字のピッチ(2026-12-27 ユーザー指示。前は 24.5)
X_A = START[0] + ST_L + R_L  # 抜差の左右の脚の x
X_B = X_A + PITCH
Y_HEAD = -68.0  # 中管と頭の継ぎ目の y(奥まで差し込んだ位置)。右の曲げを F 管 3 の曲率に近づけるため 6 下げた(2026-12-29 ユーザー指示。前は −62 で、曲げは R 51.9・48.9。9 下げると F 管の戻りに 0.7 食い込む)
GAP = 1.0  # 中管の開いた端と管の端の間(p_slides.GAP と同じ)
ST_A = 5.0  # f_loop_tube_v4 の、L 字のあとの直線(2026-12-29 ユーザー指示。前は 10)
LEN_A = START[1] - R_L - ST_A - GAP - Y_HEAD  # 左の中管の長さ(37)。外管の +Y の端を動かさず、抜差を下げた分だけ長い。直線を ST_A まで詰めた分だけ長くする(2026-12-29 ユーザー指示。前は 26)
LEN_B = 32.0  # 右の中管の長さ(2026-12-29 ユーザー指示で少し長く。前は 30)。外管に入る長さはどちらもこれより 6 短い(桂の分)ので 25・26。最低 20 入れる(2026-12-27 ユーザー指示)。前は 55・42 → 20・35(長すぎ)→ 12・22(短すぎ)
Y_A, Y_B = Y_HEAD + LEN_A + GAP, Y_HEAD + LEN_B + GAP  # 左右の脚の、つながる管の端の y(そこから −Y が抜差)
ST_B, ST_V1 = 5.0, 2.0  # 135° の曲げの前後の直線。抜差の側は 3 → 5(2026-12-29 ユーザー指示)
EASE = (9.0, 30.0, 14.0)  # 今の解は R1 40.2・R2 52.4、頂点の y 29.39。曲率が変わる長さ: 第 1 の側の直線 → R1 → R2 → 抜差の側の直線
FLAT = 48.0  # 長いほど平面が急になり、上を横切る F 管の戻りから離れる(2026-12-29。前は 28)。第 1 の枝管の端面から、平面を離れて水平に戻るまでの道のり(ST_V1 を含む)
D45 = math.sqrt(0.5)
V1_PORT = (35.0 + 17.5 * D45, 17.5 * D45)  # 第 1 の 1 階右上の枝管の端面(外向きは (1, 1))


@memo("pine_f_loop_curve")
def curve():
    """右の脚の直線の終わりから第 1 の枝管の端面まで: 点と、曲げの半径(第 1 の側・抜差の側)・平面図の一番上の y・Z の一番急な傾き。"""
    import numpy as np
    from scipy.optimize import least_squares

    def shape(x):  # 第 1 の枝管の端面から外へ(時計回り)
        w = np.array([ST_V1, *EASE[:2], x[2], EASE[2]])
        v = np.array([0, 0, 1 / x[0], 1 / x[1], 1 / x[1], 0])
        at = np.r_[0, np.cumsum(w)]
        s = np.linspace(0, at[-1], 1201)
        i = np.clip(np.searchsorted(at[1:], s), 0, len(w) - 1)
        q = np.clip((s - at[i]) / w[i], 0, 1)
        k = v[i] + (v[i + 1] - v[i]) * q * q * (3 - 2 * q)
        th = math.pi / 4 - np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * s[1]
        d = np.c_[np.cos(th), np.sin(th)]
        return s, np.array(V1_PORT) + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0) * s[1]], th

    def miss(x):
        _, p, th = shape(x)
        return np.r_[p[-1] - [X_B, Y_B + ST_B], (th[-1] + math.pi / 2) * 100] / 10

    sol = least_squares(miss, [42, 52, 75], bounds=([20, 20, 5], [90, 200, 150]))
    if sol.cost > 1e-10:
        raise ValueError(f"F 管のループ: 条件を満たす形がない(残り {sol.cost:.2g})")
    s, xy, _ = shape(sol.x)
    xy = xy[::-1]
    v, run = s[-1] - s, FLAT - ST_V1  # v: 第 1 の枝管の端面からの道のり
    x_f, dx, ddx = (float(np.interp(FLAT, v[::-1], q[::-1])) for q in (xy[:, 0], -np.gradient(xy[:, 0], s), np.gradient(np.gradient(xy[:, 0], s), s)))
    k = (Z_V4 - Z_V1) / (X_B - x_f + dx * run / 2)  # 平面の傾き dz/dx。水平に戻す所は、傾きがなだらかに 0 になる高さの分
    h = Z_V4 - k * (X_B - x_f) - Z_V1  # 平面を離れる所の、第 1 の枝管からの高さ
    a = np.linalg.solve([[1, 1, 1], [3, 4, 5], [6, 12, 20]], [h, k * dx * run, k * ddx * run**2])  # 5 次式: 枝管の側で高さ・傾き・傾きの変化が 0、平面の側でどれも平面と同じ
    q = np.clip((v - ST_V1) / run, 0, 1)
    zs = np.where(v >= FLAT, Z_V4 - k * (X_B - xy[:, 0]), Z_V1 + a[0] * q**3 + a[1] * q**4 + a[2] * q**5)
    u = np.linspace(0, s[-1], 45)
    z = np.interp(u, s, zs)
    pts = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1]), z]
    return {"points": [tuple(float(c) for c in q) for q in pts], "r": [float(c) for c in sol.x[:2]], "top_y": float(xy[:, 1].max()), "slope_deg": math.degrees(math.atan(np.abs(np.gradient(zs, s)).max())), "plane_deg": math.degrees(math.atan(k))}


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
