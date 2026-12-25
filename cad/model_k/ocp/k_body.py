"""model_k の管体組立の管: 主管補助管と F 管 2(2026-12-24 ユーザー指示)。芯線は k_route.solve で、周りの部品との隙間を条件に解く。

- main_aux: 第 4 の 2 階 −Y の枝管(+Z 側へ 45°)→ 主管抜差の中管 1。B♭ の戻りの直管 bb_s1 の上を越える。
- F 管 2: 第 4 の 2 階 −X → −X へ出て、+X を向いた F 管抜差の中管 2(−Y 側)へ(2026-12-24 ユーザー指示)。中間部は、1番管に平行な平面(f2_plane)の上で、
  ベルの内円をオフセットした円に乗せる。
- F 管 1: 第 1 の 1 階 +X → ベルの下を時計回りに(−Y 側を)→ F 管抜差の中管 1(+Y 側)。大部分は、中管の平面をベルの平面で鏡映した
  平面(f1_plane)の上で、ベルの内円を外側へずらした円(f1_guide)に乗せる(2026-12-24 ユーザー指示)。y −120 から内側へ巻き込みながら上がり、+X を向いて中管へ。
第 1〜3 の軸のまわりは、回転子と連絡棒のために半径 RESERVE_R・高さ RESERVE_Z まで空けておく(レバーはまだ作っていない)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/valves/ocp") not in sys.path:
    sys.path.append(str(ROOT / "cad/valves/ocp"))

import k_route as R  # noqa: E402
import k_slides as KS  # noqa: E402
from k_solved import solved  # noqa: E402
from shape_cache import memo, part  # noqa: E402

RI = 137.5  # ベルの曲げの内側の円の半径
RESERVE_R, RESERVE_Z = 17.0, 92.0
R_OUT = 7.8  # 外管の端のつばの半径(管の部分は 6.8)
V1_F_EXIT = (52.5, 10.0, 17.0)  # 第 1 の 1 階右の枝管の出口(+X 向き)
GAP_BELL = 3.4


def bell_points(step=4.0):
    """ベルと 1番管の(芯線の点, 外面の半径)。"""
    import bell03_surface as BS
    import bell_place as BP
    import k_branch1 as B1
    import model_k as K
    import numpy as np

    m = np.array(K.bell_matrix())
    cl = BS.centerline()
    t = np.linspace(0, 1, int(cl.length / step))
    p = np.array([list(cl.position_at(v)) for v in t]) @ m[:3, :3].T + m[:3, 3]
    ld, dd = BS.read_ld(BS.LD_CSV)
    w = B1.wire()
    u = np.linspace(0, 1, int(w.length / step))
    s, d = B1.inner_diameter(w.length)
    return (np.r_[p, [list(w.position_at(v)) for v in u]], np.r_[np.interp(t * cl.length, ld, dd), np.interp(u * w.length, s, d)] / 2 + BP.WALL)


def bb_points():
    """B♭ の戻り(bb_u1・bb_s1・bb_u2)の芯線の点。"""
    import k_tubes as T
    import numpy as np

    a, b = np.array(T.BB_U1_START), np.array(T.bb_u1_end())
    r = np.linalg.norm((b - a)[1:]) / 2
    top, c = max(a[0], b[0]) + T.U_STRAIGHT, (a + b) / 2
    q = np.linspace(0, np.pi, 40)[:, None]
    arc = np.r_[1.0, 0, 0] * (top + r * np.sin(q)) + (c + (a - c) * np.cos(q)) * np.r_[0.0, 1, 1]
    s = np.arange(T.bb_u2_ends()[0][0], top, 3.0)
    return np.r_[arc, np.c_[s, np.full(len(s), b[1]), np.full(len(s), b[2])], T.bb_u2_axis(3.0)]


def valve_points(xs):
    """軸 x が xs の植込の、よける円柱の芯の点。第 4 は (−70, 10)。"""
    import numpy as np

    z = np.arange(0.0, RESERVE_Z - RESERVE_R + 1, 4.0)
    return np.concatenate([np.c_[np.full(len(z), x), np.full(len(z), 10.0 if x == -70.0 else 0.0), z] for x in xs])


AUX_BEND_END_X = -10.0  # 主管補助管の曲げの終わり。ここから中管 1 までは一直線(2.0 だと Z が 0.3 行き過ぎて戻る)


def solve_aux(**kw):
    """枝管から 1 つのゆるい曲げで +X へ向け、あとは中管 1 の芯の延長の上を一直線に。"""
    import model_k as K

    e, d = K.v4_y_exit("F2")
    q, dq = KS.tube_end("main_slide", 1)
    obs = [(bb_points(), 6.4, 1.0), (valve_points([-35.0, 0.0, 35.0]), RESERVE_R, 0.5)]
    return R.solve(e, d, q, dq, [(-52, q[1], 70)], obs, **{"rmin": 25.0, "straight": (5.0, q[0] - AUX_BEND_END_X), "n": 10, **kw})


def aux_inputs():
    import model_k as K

    return {"第 4 の口": K.v4_y_exit("F2"), "主管抜差の中管 1": KS.tube_end("main_slide", 1), "AUX_BEND_END_X": AUX_BEND_END_X}


@solved("main_aux_route", aux_inputs)
def main_aux_route():
    return solve_aux()


@part("k_main_aux")
def main_aux():
    return R.tube(main_aux_route())


def slide_points(skip):
    """主管抜差・F 管抜差の芯線の点。F 管の中管 skip(1・2)は、つながる相手なので除く。"""
    import numpy as np

    f = KS.axes("f_slide")
    y = KS.legs("f_slide")[skip - 1]
    return np.r_[KS.axes("main_slide"), f[np.abs(f[:, 1] - y) > 1.0]]


F2_GAP = 6.4 + 1.4  # F 管 2 の芯と、1番管・朝顔の外面の距離(2026-12-24 ユーザー指示)
F2_MID_Y = (-80.0, -110.0)  # 中間部: f2_plane の上で、Z から見てベルの内円を内側へオフセットした円に乗せる y の範囲(2026-12-24 ユーザー指示)
F2_OFFSET = 8.0  # ベルの内円(半径 RI)から内側へのオフセット
F2_RAMP = (6.0, 16.0)  # 最初の曲げの、曲率の立ち上がり・下がりの長さ
F2_SLIDE_STRAIGHT = 5.0  # 抜差の中管 2 の側の直線(2026-12-24 ユーザー指示。30 のうち 25 を中管 2 にした)
F2_STRAIGHT = 5.0  # 第 4 の口の側の直線
F2_GAP_MIN = 1.4  # 朝顔・1番管との隙間(F2_GAP − 6.4)


def f2_plane_inputs():
    import k_branch1 as B1
    import model_k as K

    return {"1番管(ベル平面の中)": B1.planar(), "ベルの置き方": K.bell_matrix(), "F2_GAP": F2_GAP}


@solved("f2_plane", f2_plane_inputs)
def f2_plane():
    """F 管 2 の中央部の芯線を載せる平面 n·p = c: 1番管(ベルの平面の中にある部分)の +Z 側で、外面からほぼ F2_GAP。1番管は先細りなので最小二乗で当てはめる。
    dict: n・c・dist(1番管の外面からの距離の最小・最大)。"""
    import bell_place as BP
    import k_branch1 as B1
    import model_k as K
    import numpy as np
    from scipy.optimize import least_squares

    p = np.array(B1.planar())
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    w = B1.wire()
    u = np.linspace(0, s[-1], 80)  # 平面の中の部分だけ
    q = np.array([list(w.position_at(v / w.length)) for v in u])
    r = np.interp(u, *B1.inner_diameter(w.length)) / 2 + BP.WALL
    n0 = np.array(K.bell_matrix())[:3, 2]
    n0 = n0 * np.sign(n0[2])

    def plane(x):
        n = np.array([x[0], x[1], 1.0])
        return n / np.linalg.norm(n), x[2]

    def dist(x):
        n, c = plane(x)
        return c - q @ n - r

    x = least_squares(lambda x: dist(x) - F2_GAP, [n0[0] / n0[2], n0[1] / n0[2], float((q @ n0).mean()) + 15], x_scale=[0.01, 0.01, 1.0]).x
    n, c = plane(x)
    return {"n": n.tolist(), "c": float(c), "dist": [float(dist(x).min()), float(dist(x).max())], "tilt": float(np.degrees(np.arccos(n @ n0)))}


def solve_f2(offset=F2_OFFSET, ramp=F2_RAMP):
    """第 4 の 2 階 −X の口(直線 5)→ 中間部の終わり(F2_MID_Y)。bb_u2 とベルの間を上がる。
    Z から見た形は曲率から直接作る(自由な曲線を解くと、途中で曲がりが抜けてうねって見えた。2026-12-24):
    曲率 0 → 最初の曲げ → 一定。ベルの内円のオフセット円に接し、あとはずっとその円の上。
    高さは、中間部では f2_plane、そこまでは道のりの 5 次 B スプラインで、曲がりの変化を小さく、隙間を条件に解く。
    dict: pts(直線のあとの点)・rmin・length・gaps など。"""
    import model_k as K
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import fsolve, least_squares

    c = np.array(K.BELL_CENTER[:2])
    a = np.array([K.V4_X - K.V4_TUBE_END - F2_STRAIGHT, K.V4_Y])
    z0, r1 = K.FLOORS["F2"], RI - offset
    pl = f2_plane()
    pn = np.array(pl["n"])

    def smooth(u):
        u = np.clip(u, 0, 1)
        return u**3 * (10 - 15 * u + 6 * u * u)

    def bend(x):  # 曲げの終わりまでの (点, 向き)
        kp, lp = x
        s = np.linspace(0, ramp[0] + lp + ramp[1], 1201)
        k = kp * smooth(s / ramp[0]) + (1 / r1 - kp) * smooth((s - ramp[0] - lp) / ramp[1])
        h = np.diff(s)
        th = np.pi + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2 * h)]
        d = np.c_[np.cos(th), np.sin(th)]
        return a + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * h[:, None], axis=0)], d

    def touch(x):
        p, d = bend(x)
        return p[-1] + r1 * np.array([-d[-1][1], d[-1][0]]) - c

    x, _, ok, msg = fsolve(touch, [1 / 20, 8.0], full_output=True)
    assert ok == 1 and x[1] > 0, (msg, x)
    p, _ = bend(x)
    q = p[-1] - c
    f0 = np.arctan2(q[1], q[0]) % (2 * np.pi)
    fj, f1 = (np.pi + np.arcsin((c[1] - y) / r1) for y in F2_MID_Y)  # 中間部の始まり・終わりの角度

    def ring(f):
        return c + r1 * np.c_[np.cos(f), np.sin(f)]

    xy = np.r_[p, ring(np.linspace(f0, fj, 1201))[1:]]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    u = np.linspace(0, s[-1], 241)
    xy = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1])]
    e = np.array([np.cos(fj), np.sin(fj)])
    zj, zj1, zj2 = (pl["c"] - pn[:2] @ (c + r1 * e)) / pn[2], -(pn[:2] @ [-e[1], e[0]]) / pn[2], (pn[:2] @ e) / r1 / pn[2]  # 平面の高さ・傾き・曲がり
    n = 10
    b0, b1, b2, b3 = (R.basis(n, len(u), i) / s[-1] ** i for i in range(4))
    fix = np.vstack([b0[0], b1[0], b2[0], b0[-1], b1[-1], b2[-1]])  # 両端の高さ・傾き・曲がり
    base = np.linalg.lstsq(fix, [z0, 0, 0, zj, zj1, zj2], rcond=None)[0]
    null = np.linalg.svd(fix)[2][6:].T
    bp, br = bell_points()
    near = (bp[:, 0] < -60) & (bp[:, 1] > -140)
    aux = R.points(main_aux_route())
    v4 = valve_points([-70.0])
    v4 = v4[v4[:, 2] < 60]
    bb = bb_points()
    bb = bb[bb[:, 0] < -40]
    aux = aux[aux[:, 0] < -40]
    obs = [("bell", bp[near], br[near], F2_GAP_MIN), ("bb", bb, 6.4, 1.0), ("aux", aux, 6.4, 1.0), ("v4", v4, 15.0, 0.5)]

    def gaps(z):
        t = np.c_[xy, z]
        return [np.sqrt(((t[:, None] - o[None]) ** 2).sum(2)) - r - 6.4 for _, o, r, _ in obs]

    def resid(y):
        g = base + null @ y
        out = [b2 @ g * 30, b3 @ g * 300, np.maximum(-(b1 @ g), 0) * 100]
        return np.concatenate(out + [np.maximum(o[3] - m.min(1), 0) * 6 for o, m in zip(obs, gaps(b0 @ g))])

    first = np.interp(-xy[:, 1], [-10, 1, 11, 26, 45, 61, 80], [z0, 40, 48, 57, 67, 73, zj])  # bb_u2 の上を越える初期の形
    y0 = np.linalg.lstsq(b0 @ null, first - b0 @ base, rcond=None)[0]
    g = base + null @ least_squares(resid, y0).x
    z = b0 @ g
    m = gaps(z)
    end = ring(np.linspace(fj, f1, 41))[1:]
    pts = np.r_[np.c_[xy, z], np.c_[end, (pl["c"] - end @ pn[:2]) / pn[2]]]
    u = np.r_[u, u[-1] + r1 * np.linspace(0, f1 - fj, 41)[1:]]
    sp = CubicSpline(u, pts)
    d1, d2 = sp(u, 1), sp(u, 2)
    k = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    kz = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.hypot(d1[:, 0], d1[:, 1]) ** 3
    return {"pts": pts.tolist(), "rmin": float(1 / k.max()), "kz": kz.tolist(), "slope": (b1 @ g).tolist(), "ddz": (b2 @ g).tolist(),
            "length": float(F2_STRAIGHT + np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()),
            "gaps": {o[0]: [float(q.min()), pts[int(q.min(1).argmin())].round(1).tolist()] for o, q in zip(obs, m)}}


def f2_inputs():
    import model_k as K

    return {"第 4 の口": (K.V4_X - K.V4_TUBE_END, K.V4_Y, K.FLOORS["F2"]), "f2_plane": (f2_plane()["n"], f2_plane()["c"]), "ベルの中心": K.BELL_CENTER, "RI": RI,
            "F2_MID_Y": F2_MID_Y, "F2_OFFSET": F2_OFFSET, "F2_RAMP": F2_RAMP, "F2_STRAIGHT": F2_STRAIGHT, "F2_GAP_MIN": F2_GAP_MIN}


@solved("f2_route", f2_inputs)
def f2_route():
    return solve_f2()


def f2_tail_inputs():
    return {"f2_route の終わり": f2_route()["pts"][-1], "f2_plane": f2_plane()["n"], "F 管抜差の中管 2": KS.tube_end("f_slide", 2), "F2_OFFSET": F2_OFFSET,
            "F2_SLIDE_STRAIGHT": F2_SLIDE_STRAIGHT}


@solved("f2_tail", f2_tail_inputs)
def f2_tail():
    """中間部の終わり(オフセット円の上、y = F2_MID_Y[1])→ 中管 2 の手前の直線の始まり(k_route.ease)。dict: pts・rmin・length・kz。"""
    import numpy as np

    q, dq = KS.tube_end("f_slide", 2)
    b = np.array(q) - F2_SLIDE_STRAIGHT * np.array(dq)
    return leave_circle(f2_route()["pts"][-1], RI - F2_OFFSET, f2_plane()["n"], b, dq, F2_SLIDE_STRAIGHT)


def leave_circle(a, r1, n, b, tb, straight):
    """ベルの内円と同心の円(半径 r1、法線 n の平面の上、反時計回り)を点 a で離れ、b へ向き tb(水平)で入る曲線。straight: b から先の直線(長さに足す)。"""
    import model_k as K
    import numpy as np

    a, n = np.array(a), np.array(n)
    e = (a[:2] - K.BELL_CENTER[:2]) / r1
    t = np.array([-e[1], e[0]])
    s, xy, k = R.ease(a, t, r1, b, tb)
    pts, rmin = R.rise(s, xy, [a[2], -(n[:2] @ t) / n[2], (n[:2] @ e) / r1 / n[2]], [b[2], 0, 0])
    return {"pts": pts[::5].tolist(), "rmin": rmin, "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() + straight), "kz": k[::5].tolist()}


@part("k_f_tube_2")
def f_tube_2():
    """第 4 の口 → F 管抜差の中管 2(隙間 1)。直線・曲線(1 本のスプライン)・直線。"""
    from build123d import Edge, Vector

    import model_k as K

    p, q = f2_route()["pts"], f2_tail()["pts"]
    mid = [Vector(*v) for v in [*p[::7], *q[4::4]]]
    end = KS.tube_end("f_slide", 2)[0]
    e = Edge.make_spline(mid, tangents=[Vector(-1, 0, 0), Vector(1, 0, 0)], scale=False)
    return R.sweep([Edge.make_line(Vector(K.V4_X - K.V4_TUBE_END, *p[0][1:]), mid[0]), e, Edge.make_line(mid[-1], Vector(*end))])


F1_OFFSET = 3.0  # F 管 1 の芯線を、ベルの内円(半径 RI)から外側へずらす量(暫定。2026-12-24 ユーザー指示)
F1_JOIN_Y = -40.0  # 第 1 の側で円に乗る y(2026-12-24 ユーザー指示)
F1_GAP = 1.4  # 円に乗る中間部での、ベルの細い側との表面の距離(最小)。平面をこの距離まで平行移動する(2026-12-24 ユーザー指示)
F1_LEAVE_Y = -120.0  # +X 側で円を離れ、内側へ巻き込み始める y(2026-12-24 ユーザー指示)
F1_SLIDE_STRAIGHT = 30.0  # 抜差の中管 1 の側の直線(暫定。ユーザー指示)
F1_STRAIGHT = 5.0  # 第 1 の口の側の直線


def f1_plane_inputs():
    import model_k as K

    return {"ベルの置き方": K.bell_matrix(), "中管の平面": (KS.PLANE_A, KS.PLANE_B), "ベルの中心": K.BELL_CENTER, "RI": RI, "F1_OFFSET": F1_OFFSET, "F1_GAP": F1_GAP,
            "F1_JOIN_Y": F1_JOIN_Y, "F1_LEAVE_Y": F1_LEAVE_Y}


@solved("f1_plane", f1_plane_inputs)
def f1_plane():
    """F 管 1 の大部分を載せる平面 n·p = c: 主管・F 管抜差の中管の平面を、ベルの芯線の平面で鏡映した物(−Z 側)を、
    中間部とベルの細い側の表面の距離が F1_GAP になるまでベルの側へ平行移動した物。
    dict: n・c・tilt(ベルの平面との角度)・shift(鏡映した位置からの移動量)。"""
    import model_k as K
    import numpy as np
    from scipy.optimize import brentq

    m = np.array(K.bell_matrix())
    b, o = m[:3, 2], m[:3, 3]
    n = np.array([0.0, -KS.PLANE_A, 1.0])
    ln = np.linalg.norm(n)
    n, c = n / ln, KS.PLANE_B / ln
    q = n * c  # 元の平面の点を 1 つ鏡映する
    q = q - 2 * ((q - o) @ b) * b
    n = n - 2 * (n @ b) * b
    n = n * np.sign(n[2])
    c = float(n @ q)
    bp, br = bell_points(2.0)
    near = (bp[:, 0] > 60) & (br < 15)

    def gap(d):
        g = on_f1_circle(n, c + d)
        return float((np.linalg.norm(g[:, None] - bp[near][None], axis=2) - br[near]).min()) - 6.4

    d = brentq(lambda d: gap(d) - F1_GAP, 0.0, 10.0, xtol=1e-4)
    return {"n": n.tolist(), "c": c + d, "tilt": float(np.degrees(np.arccos(abs(n @ b)))), "shift": d}


def on_f1_circle(n, c):
    """平面 n·p = c の上で、Z から見てベルの内円を F1_OFFSET 外側へずらした円の点(y = F1_JOIN_Y → F1_LEAVE_Y、+X 側)。"""
    import model_k as K
    import numpy as np

    a = np.linspace(*(np.arcsin((y - K.BELL_CENTER[1]) / (RI + F1_OFFSET)) for y in (F1_JOIN_Y, F1_LEAVE_Y)), 41)
    xy = np.array(K.BELL_CENTER[:2]) + (RI + F1_OFFSET) * np.c_[np.cos(a), np.sin(a)]
    return np.c_[xy, (c - xy @ np.asarray(n)[:2]) / n[2]]


def f1_guide_inputs():
    import model_k as K

    return {"f1_plane": (f1_plane()["n"], f1_plane()["c"]), "ベルの中心": K.BELL_CENTER, "RI": RI, "F1_OFFSET": F1_OFFSET, "F1_JOIN_Y": F1_JOIN_Y, "F1_LEAVE_Y": F1_LEAVE_Y}


@solved("f1_guide", f1_guide_inputs)
def f1_guide():
    """f1_plane の上の円の点(第 1 の側 → 抜差の側)。"""
    import numpy as np

    pl = f1_plane()
    return on_f1_circle(np.array(pl["n"]), pl["c"]).tolist()


def f1_head_inputs():
    return {"f1_guide の始まり": f1_guide()[0], "f1_plane": f1_plane()["n"], "第 1 の口": V1_F_EXIT, "RI": RI, "F1_OFFSET": F1_OFFSET, "F1_STRAIGHT": F1_STRAIGHT}


@solved("f1_head", f1_head_inputs)
def f1_head():
    """円に乗る点(y = F1_JOIN_Y)→ 第 1 の口の手前の直線の始まり(流れと逆向きに解く。k_route.ease)。"""
    b = (V1_F_EXIT[0] + F1_STRAIGHT, *V1_F_EXIT[1:])
    return leave_circle(f1_guide()[0], RI + F1_OFFSET, f1_plane()["n"], b, (-1.0, 0.0, 0.0), F1_STRAIGHT)




F1_ALONG = 6.4 + 1.4  # ベル平面の中で 1番管に沿わせる所の、1番管の内側の輪郭から F 管 1 の芯線までの距離(2026-12-24 ユーザー指示)
F1_ROLL = 140.0  # 1番管の下から内側へ回り込むのに使う、1番管の芯線に沿った長さ
F1_ALONG_END = -98.0  # 1番管から内へ離れ始める所(ベルの内円の中心から見た角度、度)。ここまでは必ず 1番管の内側に沿う(強い条件、2026-12-25 ユーザー指示)


def bell_plane():
    """ベルの芯線が乗る平面 n·p = c(n は +Z 側。水平から約 4.5° 傾き、−Y ほど高い)。"""
    import model_k as K
    import numpy as np

    m = np.array(K.bell_matrix())
    n = m[:3, 2] * np.sign(m[2, 2])
    return n, float(n @ m[:3, 3])


def f1_along_inputs():
    import k_branch1 as B1
    import model_k as K

    return {"1番管(ベル平面の中)": B1.planar(), "ベルの置き方": K.bell_matrix(), "f1_plane": (f1_plane()["n"], f1_plane()["c"]), "ベルの中心": K.BELL_CENTER, "RI": RI,
            "F1_OFFSET": F1_OFFSET, "F1_LEAVE_Y": F1_LEAVE_Y, "F1_ALONG": F1_ALONG, "F1_ROLL": F1_ROLL, "F1_ALONG_END": F1_ALONG_END}


@solved("f1_along", f1_along_inputs)
def f1_along():
    """円を離れる点(F1_LEAVE_Y)→ 1番管のまわりを下から内側へ回り込んでベル平面へ上がる → ベル平面の中で、1番管の内側の輪郭から F1_ALONG の線に沿う。
    1番管の芯線に直交する断面の中の極座標(距離・角度)を、円の続きから目標へ滑らかに(両端で G2)移す。点列(約 1 mm おき)。"""
    import k_branch1 as B1
    import bell_place as BP
    import model_k as K
    import numpy as np
    from scipy.interpolate import CubicSpline

    roll, end = F1_ROLL, F1_ALONG_END  # 引数の既定値にすると、値を変えてもキャッシュが気づかない
    w = B1.wire()
    u = np.linspace(0, 1, int(w.length / 2))
    sl, dd = B1.inner_diameter(w.length)
    sp = CubicSpline(u * w.length, np.array([list(w.position_at(v)) for v in u]))
    s = np.arange(0, w.length * 0.8, 1.0)
    p, tan = sp(s), sp(s, 1)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    n, _ = bell_plane()
    c = np.array(K.BELL_CENTER[:2])
    inw = np.cross(tan, n)
    inw /= np.linalg.norm(inw, axis=1)[:, None]
    inw *= np.sign(((c - p[:, :2]) * inw[:, :2]).sum(1))[:, None]
    down = np.cross(tan, inw)
    down *= -np.sign(down @ n)[:, None]
    # 円の続き(F 管 1 の平面の上)と、断面との交点
    pl = f1_plane()
    a0 = np.arcsin((F1_LEAVE_Y - c[1]) / (RI + F1_OFFSET))
    a = np.linspace(a0, a0 - np.radians(110), 2000)
    g = np.c_[c + (RI + F1_OFFSET) * np.c_[np.cos(a), np.sin(a)], np.zeros(len(a))]
    g[:, 2] = (pl["c"] - g[:, :2] @ np.array(pl["n"])[:2]) / pl["n"][2]
    s0 = float(s[int(np.argmin(np.linalg.norm(p - g[0], axis=1)))])
    ang = np.degrees(np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]))
    on = (s >= s0) & (ang < 0) & (ang >= end)
    out = []
    for k in np.flatnonzero(on):
        h = (g - p[k]) @ tan[k]
        near = np.linalg.norm(g - p[k], axis=1) < 60
        i = int(np.flatnonzero(near[1:] & (h[1:] * h[:-1] <= 0))[0]) if (near[1:] & (h[1:] * h[:-1] <= 0)).any() else int(np.argmin(np.where(near, abs(h), 1e9)))
        i = min(i, len(g) - 2)
        f = np.clip(-h[i] / (h[i + 1] - h[i]), -1, 2)
        o = g[i] + f * (g[i + 1] - g[i]) - p[k]
        x, y = o @ inw[k], o @ down[k]
        q, qr = (v**3 * (10 - 15 * v + 6 * v * v) for v in (min((s[k] - s0) / r, 1.0) for r in (roll, roll * 0.5)))  # 距離は先に合わせる(途中で 1番管に近づかない)
        rho = (1 - qr) * np.hypot(x, y) + qr * (np.interp(s[k], sl, dd) / 2 + BP.WALL + F1_ALONG)
        phi = (1 - q) * np.arctan2(y, x)
        out.append(p[k] + rho * (np.cos(phi) * inw[k] + np.sin(phi) * down[k]))
    return np.array(out).tolist()


F1_LINE_X = 0.0  # 1番管から離れて折り返したあと、+X へ走る直線の始まり(折り返しの最小半径がほぼいちばん大きくなる x)
BELL_C = (5.0, -50.0)  # ベルの内円の中心(model_k.BELL_CENTER の x・y)
F1_RISE = 100.0  # 1番管から離れたあと、ベル平面へ上がりきるまでの道のり
F1_BACK = (-68.5, 51.0)  # 2 つの U 字管の間の、−X へ戻る直線の (y, z)。U 字管 2 の面を約 40° に立てて吹込管をよける y(2026-12-25 ユーザー指示)。z は 51 より下げない
F1_U1_PITCH = 43.639  # U 字管 1 のピッチ。+X へ走る直線が y = −110 になる値(2026-12-25 ユーザー指示の A 案)
F1_U1_X = 54.766  # U 字管 1 の曲がり始めの x。F 管の全長が tools/f_length.py の目標になるように決める
F1_U2_X = -13.0  # U 字管 2 の曲がり始めの x。吹込管の下をくぐれる位置(隙間は芯線での計算で約 1.5)
F1_J1_X = 5.0  # F 管 1 と J 字管 1 の継ぎ目(桂の中央)の x。+X へ走る直線の上(2026-12-26 ユーザー指示)
F1_J2_X = 25.0  # J 字管 1 と 2 の継ぎ目(桂の中央)の x。−X へ戻る直線の上で、B♭ 第 1 の左の外管の真上(支柱が桂に乗る。2026-12-26 ユーザー指示。前は 11.5)


def f1_line():
    """+X へ走る直線の (y, z)。ベル平面の上で、F1_BACK から F1_U1_PITCH 離れた −Y 側(2026-12-25 ユーザー指示: model202611 のような U ターン式)。"""
    n, c = bell_plane()
    k, (y0, z0) = -float(n[1] / n[2]), F1_BACK
    h = float(c / n[2]) + k * y0 - z0  # y = y0 − t のとき z − z0 = h − k·t
    t = (h * k + ((h * k) ** 2 - (1 + k * k) * (h * h - F1_U1_PITCH**2)) ** 0.5) / (1 + k * k)
    return y0 - t, z0 + h - k * t


def f1_turn_inputs():
    return {"f1_along": f1_along(), "+X へ走る直線": (F1_LINE_X, *f1_line()), "ベル平面": bell_plane(), "BELL_C": BELL_C, "F1_RISE": F1_RISE}


@solved("f1_turn", f1_turn_inputs)
def f1_turn():
    """1番管から離れる点(f1_along の終わり)→ 時計回りに、内円より外へ出ずに内へ折り返す → +X へ走る直線(f1_line)の始まり。両端は G2。
    dict: along(f1_along のうち使う部分)・pts・rmin・length(along 込み)。"""
    import numpy as np
    from scipy.interpolate import BPoly, CubicSpline

    al, line = np.array(f1_along()), f1_line()
    h = np.r_[0, np.cumsum(np.linalg.norm(np.diff(al[:, :2], axis=0), axis=1))]
    sp = CubicSpline(h, al)
    a, d1, d2 = sp(h[-4]), sp(h[-4], 1), sp(h[-4], 2)
    al = np.r_[al[:-4], [a]]
    e = np.array([1.0, -1.0])  # ease は反時計回りなので y を裏返して解く
    s, xy, _ = R.ease(a[:2] * e, d1[:2] * e, 1 / abs(float(d1[0] * d2[1] - d1[1] * d2[0])), np.array([F1_LINE_X, line[0]]) * e, (1.0, 0.0), inward=True)
    far = np.linalg.norm(xy * e - np.array(BELL_C), axis=1)
    assert far.max() < far[0] + 0.05, f"1番管に沿う線より外へ出ている: {far.max() - far[0]:.2f}"  # 強い条件(2026-12-25 ユーザー指示)
    # 高さ: ベル平面からの離れを、道のり F1_RISE で 0 にし、その先は平面の上を走る
    pn, pc = bell_plane()
    k, z0 = -float(pn[1] / pn[2]), float(pc / pn[2])
    n = int(np.searchsorted(s, F1_RISE))
    off = np.zeros(len(s))
    off[:n] = BPoly.from_derivatives([0, F1_RISE], [[float(a[2] - k * a[1] - z0), float(d1[2] - k * d1[1]), float(d2[2] - k * d2[1])], [0.0, 0.0, 0.0]])(s[:n])
    p = np.c_[xy * e, z0 + k * xy[:, 1] * e[1] + off]
    v = CubicSpline(s, p)
    v1, v2 = v(s, 1), v(s, 2)
    rmin = float((np.linalg.norm(v1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(v1, v2), axis=1), 1e-9)).min())
    n = sum(float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()) for q in (al, p))
    return {"along": al.tolist(), "pts": p[::5].tolist(), "rmin": rmin, "length": n}


def f1_us():
    """向かい合う U 字管 2 つ(ubows.u_bow、両端に直線 5)の (始まりの yz, 終わりの yz, 曲がり始めの x, 頭の向き)。
    1: ベル平面の直線から F1_BACK へ(先端 +X)、2: 吹込管の下をくぐって −Y 側へ、中管 1 の高さへ上がる(先端 −X)。その先は直管で外管 1 へ。"""
    q = KS.tube_end("f_slide", 1)[0]
    return [(f1_line(), F1_BACK, F1_U1_X, 1.0), (F1_BACK, (q[1], q[2]), F1_U2_X, -1.0)]


def u_plane(u):
    """u_bow の局所座標(両端が x = ∓P/2・y = 0、頭が +Y)を置く平面と、ピッチ。"""
    import numpy as np
    from build123d import Plane
    from ubows import LEG

    a, b, x, sgn = u
    d = np.array(b) - np.array(a)
    m = (np.array(a) + np.array(b)) / 2
    dx = np.array([0.0, *d]) / np.linalg.norm(d)
    return Plane(origin=(x - sgn * LEG, *m), x_dir=tuple(dx), z_dir=tuple(np.cross(dx, [sgn, 0.0, 0.0]))), float(np.linalg.norm(d))


@memo("k_f1_us")
def f1_us_line():
    """U 字管 2 つの芯線: [dict(pts・length(両端の直線 5 込み)・rmin・pitch)]。"""
    from ubows import u_bow, _UB

    out = []
    for u in f1_us():
        pl, pitch = u_plane(u)
        info = u_bow(pitch, with_solid=False)[1]
        w = pl.from_local_coords(_UB[(pitch, None, None)][0])
        out.append({"pts": [list(w.position_at(i / 100)) for i in range(101)], "length": float(w.length), "rmin": info["rmin"], "pitch": pitch})
    return out


def f1_straights():
    """U 字管の手前・間・後(中管 1 の手前まで)の直線の (始まり, 終わり)。"""
    from ubows import LEG

    (a, b, x1, _), (_, c, x2, _) = f1_us()
    return [((F1_LINE_X, *a), (x1 - LEG, *a)), ((x1 - LEG, *b), (x2 + LEG, *b)), ((x2 + LEG, *c), KS.tube_end("f_slide", 1)[0])]


def f1_tail():
    """円を離れる点から先、中管 1 の手前まで。dict: pts(芯線の点)・curve(+X へ走る直線の始まりまでの点)・rmin・length。"""
    import numpy as np

    t = f1_turn()
    curve = t["along"][:-1][::3] + t["pts"]
    st, us = f1_straights(), f1_us_line()

    def line(e):
        n = max(2, int(abs(e[1][0] - e[0][0]) / 2) + 1)
        return np.linspace(e[0], e[1], n).tolist()

    return {"curve": curve, "pts": curve + line(st[0]) + us[0]["pts"] + line(st[1]) + us[1]["pts"] + line(st[2]), "rmin": t["rmin"],
            "length": t["length"] + sum(abs(b[0] - a[0]) for a, b in st) + sum(u["length"] for u in us)}


@part("k_f_tube_1")
def f_tube_1():
    """第 1 の口 → 円 → 1番管に沿う → +X へ走る直線の途中(x = F1_J1_X)。直線・曲線(1 本のスプライン)・直線。"""
    from build123d import Edge, Vector

    c = f1_tail()["curve"]
    q = [Vector(*v) for v in [*f1_head()["pts"][::-4], *f1_guide()[4::4], *c[4:-3:4], c[-1]]]
    e = Edge.make_spline(q, tangents=[Vector(1, 0, 0), Vector(1, 0, 0)], scale=False)
    return R.sweep([Edge.make_line(Vector(*V1_F_EXIT), q[0]), e, Edge.make_line(q[-1], Vector(*f1_joints()[0]))])


def f1_joints():
    """F 管 1 の継ぎ目の中心 2 つ: F 管 1 と J 字管 1、J 字管 1 と 2。管軸はどちらも X。"""
    st = f1_straights()
    out = []
    for x, (a, b) in zip((F1_J1_X, F1_J2_X), st[:2]):
        assert min(a[0], b[0]) < x < max(a[0], b[0]), (x, a, b)  # 直線の上
        out.append((x, a[1], a[2]))
    return out


@part("k_f1_j_tubes")
def f1_j_tubes():
    """{名前: 形}: U 字管(両端の直線 5 込み)とその前後の直線を 1 本にした J 字管 2 本(2026-12-25 ユーザー指示)。
    1: 継ぎ目 1 → U 字管 1 → 継ぎ目 2、2: 継ぎ目 2 → U 字管 2 → 外管 1。"""
    from build123d import Compound, Edge, Vector
    from ubows import u_bow

    (j1, j2), st = f1_joints(), f1_straights()
    out = {}
    for i, (u, ends) in enumerate(zip(f1_us(), (((j1, st[0][1]), (st[1][0], j2)), ((j2, st[1][1]), st[2]))), start=1):
        pl, pitch = u_plane(u)
        lines = [R.sweep([Edge.make_line(Vector(*a), Vector(*b))]) for a, b in ends]
        out[f"f_tube_1_j{i}"] = Compound(children=[lines[0], pl.from_local_coords(u_bow(pitch)[0]), lines[1]])
    return out


def body():
    """[(名前, 形)]: 主管抜差・F 管抜差、主管補助管。F 管 2、F 管 1。"""
    return [*KS.slides().items(), ("main_aux_tube", main_aux()), ("f_tube_2", f_tube_2()), ("f_tube_1", f_tube_1()), *f1_j_tubes().items()]
