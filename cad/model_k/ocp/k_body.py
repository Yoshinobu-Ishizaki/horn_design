"""model_k の管体組立の管: 主管補助管と F 管 2(2026-12-24 ユーザー指示)。芯線は k_route.solve で、周りの部品との隙間を条件に解く。

- main_aux: 第 4 の 2 階 −Y の枝管(+Z 側へ 45°)→ 主管抜差の中管 1。B♭ の戻りの直管 bb_s1 の上を越える。
- F 管 2: 第 4 の 2 階 −X → −X へ出て、+X を向いた F 管抜差の中管 2(−Y 側)へ(2026-12-24 ユーザー指示)。中間部は、1番管に平行な平面(f2_plane)の上で、
  ベルの内円をオフセットした円に乗せる。
- F 管 1: 第 1 の 1 階 +X → F 管抜差の中管 1(+Y 側)。形は指示待ち。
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


@memo("k_main_aux_route")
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
F2_SLIDE_STRAIGHT = 30.0  # 抜差の中管 2 の側の直線(暫定。2026-12-24 ユーザー指示)
F2_STRAIGHT = 5.0  # 第 4 の口の側の直線
F2_GAP_MIN = 1.4  # 朝顔・1番管との隙間(F2_GAP − 6.4)


@memo("k_f2_plane")
def f2_plane():
    """F 管 2 の中央部の芯線を載せる平面 n·p = c: 1番管(ベルの平面の中にある部分)の +Z 側で、外面からほぼ F2_GAP。1番管は先細りなので最小二乗で当てはめる。
    dict: n・c・dist(1番管の外面からの距離の最小・最大)。"""
    import bell_place as BP
    import k_branch1 as B1
    import model_k as K
    import numpy as np
    from scipy.optimize import least_squares

    p = np.array(B1.centerline()["planar"])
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


@memo("k_f_tube_2_v4_route")
def f2_route():
    return solve_f2()


@memo("k_f_tube_2_tail")
def f2_tail():
    """中間部の終わり(オフセット円の上、y = F2_MID_Y[1])→ 中管 2 の手前の直線の始まり。
    Z から見た形は、曲率を 3 次 B スプライン(円の曲率から始まり 0 で終わる)で表し、変化がいちばん少なく、逆向きに曲がらない物を解く。
    高さは、両端の高さ・傾き・曲がりをそろえる 5 次式。dict: pts・rmin・length・kz。"""
    import model_k as K
    import numpy as np
    from scipy.interpolate import BPoly, BSpline, CubicSpline
    from scipy.optimize import minimize

    r1, c = RI - F2_OFFSET, np.array(K.BELL_CENTER[:2])
    a = np.array(f2_route()["pts"][-1])
    q, dq = KS.tube_end("f_slide", 2)
    b = np.array(q) - F2_SLIDE_STRAIGHT * np.array(dq)
    e = (a[:2] - c) / r1
    t = np.array([-e[1], e[0]])  # 反時計回り
    th0 = np.arctan2(t[1], t[0])
    n = 9
    kn = np.r_[[0.0] * 3, np.linspace(0, 1, n - 2), [1.0] * 3]
    u = np.linspace(0, 1, 601)
    bs = BSpline(kn, np.eye(n), 3)
    b0, b1, b2 = bs(u), bs.derivative(1)(u), bs.derivative(2)(u)

    def shape(x):  # x: 道のり / 100、内側の制御点 × r1
        ln = x[0] * 100
        k = b0 @ np.r_[1, x[1:], 0] / r1
        th = th0 + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * ln / (len(u) - 1)
        d = np.c_[np.cos(th), np.sin(th)]
        return a[:2] + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)] * ln / (len(u) - 1), th, k, ln

    def miss(x):
        xy, th, _, _ = shape(x)
        return np.r_[(xy[-1] - b[:2]) / 10, th[-1] * 10]

    def cost(x):
        g = np.r_[1, x[1:], 0]
        return np.mean((b1 @ g) ** 2) + 0.02 * np.mean((b2 @ g) ** 2)

    sol = minimize(cost, np.r_[1.45, np.linspace(1.2, 0.3, n - 2)], method="SLSQP", constraints=[{"type": "eq", "fun": miss}, {"type": "ineq", "fun": lambda x: x[1:]}], options={"maxiter": 300})
    assert sol.success and np.abs(miss(sol.x)).max() < 1e-5, sol.message
    xy, _, k, ln = shape(sol.x)
    pn = np.array(f2_plane()["n"])
    s = u * ln
    z = BPoly.from_derivatives([0, ln], [[a[2], -(pn[:2] @ t) / pn[2], (pn[:2] @ e) / r1 / pn[2]], [b[2], 0, 0]])(s)
    pts = np.c_[xy, z]
    sp = CubicSpline(s, pts)
    d1, d2 = sp(s, 1), sp(s, 2)
    kk = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    return {"pts": pts[::5].tolist(), "rmin": float(1 / kk.max()), "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() + F2_SLIDE_STRAIGHT), "kz": k[::5].tolist()}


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


def body():
    """[(名前, 形)]: 主管抜差・F 管抜差、主管補助管。F 管 2。"""
    return [*KS.slides().items(), ("main_aux_tube", main_aux()), ("f_tube_2", f_tube_2())]
